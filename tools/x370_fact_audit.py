"""Audit current-state evidence against independent relation replay and layer closure."""
from __future__ import annotations
import argparse,collections,hashlib,json,math,re,unicodedata
from pathlib import Path
from tools.x370_fact_closure import PREFIX,INFIX,load,ARMS,js

def h(s):return hashlib.sha256(s.encode() if isinstance(s,str) else s).hexdigest()
def n(s):return " ".join(unicodedata.normalize("NFKC",s).casefold().split())
def terms(s):return tuple(re.findall(r"\w+(?:['’\-]\w+)*",n(s),flags=re.UNICODE))
def extract(text):
    raw={};edge={};allkeys=collections.defaultdict(list)
    for p,line in enumerate(x for x in text.splitlines()[1:] if x):
        serial,sp,body=line.partition(". ");assert sp and serial==str(p);raw[p]=line
        if not body.endswith("."):continue
        body=body[:-1];candidates=set()
        for rel,pre,sep in PREFIX:
            l,mid,r=body[len(pre):].partition(sep)
            if body.startswith(pre) and mid and sep not in r and l and r:
                assert pre+l+sep+r==body;candidates.add((n(l),rel,n(r)))
        for rel,sep in INFIX:
            l,mid,r=body.partition(sep)
            if mid and sep not in r and l and r:
                assert l+sep+r==body;candidates.add((n(l),rel,n(r)))
        if len(candidates)==1:
            a,r,b=candidates.pop();edge[p]=(a,r,b);allkeys[a,r].append(p)
    first={k:v[0] for k,v in allkeys.items()};last={k:v[-1] for k,v in allkeys.items()}
    by=collections.defaultdict(set)
    for a,r in last:by[terms(a)].add(a)
    return raw,edge,first,last,by

def anchor(q,lookup):
    spans=[];words=terms(q)
    for start in range(len(words)):
        for end in range(len(words),start,-1):
            if words[start:end] in lookup:spans.append((start,end,lookup[words[start:end]]));break
    return {s for i,j,names in spans if not any(k<=i and j<=l and (i,j)!=(k,l) for k,l,_ in spans) for s in names}

def reach(anchors,edges,graph):
    # Independent breadth-layers using adjacency sets rather than candidate FIFO.
    adj=collections.defaultdict(set)
    for (a,r),pos in graph.items():adj[a].add(pos)
    reached=set();front=set(anchors);positions=set()
    for _ in range(5):
        next_positions=set().union(*(adj[a] for a in front)) if front else set()
        positions|=next_positions;reached|=front
        front={edges[p][2] for p in next_positions}-reached
    return positions

class Lexical:
    def __init__(self,raw,last):
        self.docs={p:collections.Counter(terms(raw[p])) for p in last.values()}
        self.length={p:sum(x.values()) for p,x in self.docs.items()}
        self.avg=sum(self.length.values())/len(self.docs)
        self.df=collections.Counter(w for doc in self.docs.values() for w in doc)
    def run(self,q,k):
        scores={};N=len(self.docs);words=sorted(set(terms(q)))
        for p,doc in self.docs.items():
            score=0.
            for w in words:
                tf=doc.get(w,0)
                if tf:
                    score+=math.log1p((N-self.df[w]+.5)/(self.df[w]+.5))*(tf*2.2)/(tf+1.2*(.25+.75*self.length[p]/self.avg))
            scores[p]=score
        return set(sorted(scores,key=lambda p:(-scores[p],-p))[:k])

def packet_check(record,positions,raw,edges,last):
    prefix=[];total=0
    for p in sorted(positions,reverse=True):
        b=len((raw[p]+"\n").encode())
        if total+b>60000:break
        total+=b;prefix.append(p)
    prefix.reverse()
    stale=sum(edges[last[edges[p][:2]]][2]!=edges[p][2] for p in prefix)
    assert record==dict(positions=prefix,digests=[h(raw[p]) for p in prefix],records=len(prefix),bytes=total,
                        truncated=len(prefix)<len(positions),stale=stale)

def run(src,out):
    manifest=json.loads((out/"manifest.json").read_text());data=(out/"evidence.jsonl").read_bytes();assert h(data)==manifest["evidence_sha256"]
    rows=[json.loads(line) for line in data.splitlines()]
    scores=[json.loads(line) for line in (out/"scored.jsonl").read_text().splitlines()]
    badchecked=False;source={};contexts={};lex={};total=0
    for r in load(src,labels=True):
        name=r["metadata"]["source"]
        if name.endswith("_6k"):continue
        key=h(r["context"]);source[name]=r
        if key not in contexts:
            contexts[key]=extract(r["context"]);raw,edges,first,last,by=contexts[key]
            lex[key]=Lexical(raw,last)
            m=manifest["contexts"][name.split("_")[-1]]
            assert m==dict(context_sha256=key,lines=len(raw),parsed=len(edges),current=len(last),oldest=len(first),
                          conflicting=sum(edges[last[k]][2]!=edges[first[k]][2] for k in last))
    assert len(rows)==len(scores)==600 and len({r["id"] for r in rows})==600
    for r,s in zip(rows,scores):
        srcrow=source[r["source"]];q=srcrow["questions"][r["index"]];assert r["id"]==h(r["source"]+":"+str(r["index"]))
        assert h(q)==r["question_sha256"] and r["context_sha256"]==h(srcrow["context"])
        raw,edges,first,last,by=contexts[r["context_sha256"]]
        a=anchor(q,by);assert sorted(h(x) for x in a)==r["anchors"]
        current=reach(a,edges,last);prior=reach(a,edges,first)
        refreshed={last[edges[p][:2]] for p in prior}
        lexical=lex[r["context_sha256"]].run(q,len(current))
        expected=dict(current=current,refresh=refreshed,stale=prior,lexical=lexical)
        changed={edges[p][:2] for p in current}!={edges[p][:2] for p in prior}
        assert changed==r["key_changed"]==s["key_changed"]
        refs={n(x) for x in srcrow["answers"][r["index"]] if isinstance(x,str) and x.strip()}
        assert sorted(h(x) for x in refs)==s["reference_alias_digests"]
        hits={}
        for name,pos in expected.items():
            packet=r["packets"][name];packet_check(packet,pos,raw,edges,last)
            hits[name]=bool(refs&{edges[p][2] for p in packet["positions"]})
            if not badchecked and packet["positions"]:
                corrupted=dict(packet,positions=packet["positions"][:-1])
                try:packet_check(corrupted,pos,raw,edges,last)
                except AssertionError:badchecked=True
                else:raise ValueError("corrupt packet accepted")
            total+=1
        assert s["id"]==r["id"] and s["source"]==r["source"] and s["index"]==r["index"]
        assert s["hit"]==hits and s["anchored"]==bool(a)
        cur={edges[i][2] for i in last.values()};old={edges[i][2] for i in first.values()}
        assert s["current_ceiling"]==bool(refs&cur) and s["old_only"]==(not bool(refs&cur) and bool(refs&old))
        assert s["packets"]=={k:{i:r["packets"][k][i] for i in ("records","bytes","truncated","stale")} for k in ARMS}
    report=json.loads((out/"report.json").read_text())
    for group,z in [(k,[s for s in scores if s["source"]==k]) for k in source]+[(k,[s for s in scores if "_"+k+"_" in s["source"]]) for k in ("sh","mh")]:
        target=report[group] if group in ("sh","mh") else report["sets"][group]
        assert target["n"]==len(z)
        for k in ("anchored","key_changed","current_ceiling","old_only"):assert target[k]==sum(s[k] for s in z)
        for arm in ARMS:
            v=target["arms"][arm];assert v["hit"]==sum(s["hit"][arm] for s in z)
            for k in ("records","bytes","truncated","stale"):assert v[k]==sum(s["packets"][arm][k] for s in z)
            assert v["gain"]==sum(s["hit"]["current"] and not s["hit"][arm] for s in z)
            assert v["loss"]==sum(not s["hit"]["current"] and s["hit"][arm] for s in z)
    assert badchecked
    result=dict(queries=len(rows),packets=total,source_histories=len(contexts),corruption_rejected=badchecked)
    (out/"audit.json").write_text(js(result));return result
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();print(js(run(a.source,a.output)))
