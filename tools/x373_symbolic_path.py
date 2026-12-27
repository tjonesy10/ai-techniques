"""Literal relation cue compiler. Catalogue developed from excluded 6K query texts."""
from __future__ import annotations
import argparse,collections,itertools,json,re,time
from pathlib import Path
from tools.x370_fact_closure import Graph,load,norm,sha,js
CUES={
 "author":("author",),"director":("director/manager","director/producer","director"),
 "ceo":("chief executive officer","chief executive","ceo"),"chair":("position of chairperson","chairperson"),
 "university":("educational institution","university","receive their education","received education","was educated"),
 "capital":("capital city","capital"),"headquarters":("headquarters","headquarter"),
 "head_state":("head of state","chief of state"),"head_government":("head of government","government"),
 "official_language":("official language",),"broadcaster":("original broadcaster",),"producer":("company is","produced by","manufacturer"),
 "music":("type of music","kind of music","genre of music","musical genre","music"),
 "prime_minister":("prime minister",),"birth":("place of birth","birthplace","was born"),
 "death":("place of death","pass away","passed away","die in","breathe his last","breathe their last","took his last breath"),
 "work":("work location","location of work","work hours","work in"),"position":("position played","position does","position","specialty"),
 "sport":("sports competition","sport","sports"),"continent":("continent",),
 "citizenship":("country of citizenship","citizenship is held","holds citizenship","held citizenship","hold citizenship","holds a citizenship","is a citizen","was a citizen","citizenship"),
 "religion":("religious affiliation","religion","faith"),"spouse":("married to","spouse","partner"),
 "founded_city":("where was founded","first established"),"founder":("person who founded","who founded","responsible for founding","founder"),
 "creator":("created by","creator"),"developer":("developer","developed by"),"performer":("performer","performed"),
 "language":("languages are spoken, written or signed","write, speak, or sign","speak, write or sign","language does","language","languages"),
 "famous":("famous for","notable work","significant creation"),"employer":("company that employs","was employed","employer","works for","worked"),
 "origin":("country of origin","country was","country where","came from","come from","originates from","originate from","originated","hails from","first developed","originally made"),
 "child":("child category","child"),"occupation":("professional role","job title","kind of work"),
 "written_language":("written in","was written")
}
# Exclude overly broad country-where cue; it occurs in arbitrary embedded clauses.
CUES["origin"]=tuple(x for x in CUES["origin"] if x!="country where")

def spans(query,anchor):
    q=norm(query);where=[m.span() for m in re.finditer(r"(?<!\w)"+re.escape(anchor)+r"(?!\w)",q)]
    if len(where)!=1:return None
    lo,hi=where[0];hits=[]
    for rel,phrases in CUES.items():
        for phrase in phrases:
            for m in re.finditer(r"(?<!\w)"+re.escape(phrase)+r"(?!\w)",q):
                if m.end()<=lo or m.start()>=hi:hits.append((m.start(),m.end(),rel))
    hits=sorted(set(hits),key=lambda t:(-(t[1]-t[0]),t[0],t[2]));chosen=[]
    for h in hits:
        if any(h[:2]==c[:2] and h[2]!=c[2] for c in chosen):return None
        if any(h[0]<c[1] and c[0]<h[1] for c in chosen):continue
        chosen.append(h)
    if not 1<=len(chosen)<=5:return None
    left=tuple(r for a,b,r in sorted(chosen,reverse=True) if b<=lo)
    right=tuple(r for a,b,r in sorted(chosen) if a>=hi)
    return left,right,sorted(chosen)
def merges(left,right):
    if not left:return {right}
    if not right:return {left}
    return {(left[0],*x) for x in merges(left[1:],right)}|{(right[0],*x) for x in merges(left,right[1:])}
def paths(g,anchor,seqs,method):
    paths=[];checks=0
    for seq in sorted(seqs):
        subj=anchor;ids=[]
        for rel in seq:
            checks+=1;lookup=g.oldest if method in ("refresh","stale") else g.latest
            pos=lookup.get((subj,rel))
            if pos is None:break
            ids.append(pos);subj=g.edges[pos][2]
        else:
            if method=="refresh":
                new=[g.latest[g.edges[i][:2]] for i in ids]
                if g.edges[new[0]][0]!=anchor or any(g.edges[a][2]!=g.edges[b][0] for a,b in zip(new,new[1:])):continue
                ids=new;subj=g.edges[ids[-1]][2]
            paths.append((seq,ids,subj))
    answers={v for _,_,v in paths};value=next(iter(answers)) if len(answers)==1 else None
    return dict(sequences=len(seqs),checks=checks,paths=[dict(relations=list(s),positions=p,edges=[dict(subject=sha(g.edges[i][0]),object=sha(g.edges[i][2]),source=sha(g.lines[i])) for i in p],answer=sha(v)) for s,p,v in paths],
                answer=sha(value) if value is not None else None,distinct=len(answers),
                stale=sum(g.latest[g.edges[i][:2]]!=i and g.edges[g.latest[g.edges[i][:2]]][2]!=g.edges[i][2] for _,p,_ in paths for i in p))
ARMS=("current","unordered","refresh","stale","direct")
def query(g,q,times=None):
    anchors=g.anchors(q)
    compiled=spans(q,anchors[0]) if len(anchors)==1 else None
    if compiled is None:
        return dict(anchors=sorted(sha(a) for a in anchors),compiled=False,cues=[],arms={k:dict(sequences=0,checks=0,paths=[],answer=None,distinct=0,stale=0) for k in ARMS})
    left,right,found=compiled;ordered=merges(left,right);unordered=set(itertools.permutations(left+right))
    groups={"current":ordered,"unordered":unordered,"refresh":ordered,"stale":ordered,"direct":ordered if len(left)+len(right)==1 else set()}
    results={}
    for a in ARMS:
        t=time.process_time();results[a]=paths(g,anchors[0],groups[a],a)
        if times is not None:times[a]+=time.process_time()-t
    return dict(anchors=sorted(sha(a) for a in anchors),compiled=True,cues=[list(z) for z in found],arms=results)
def prepare(source,out):
    start=time.process_time();data=load(source);graphs={};rows=[];parse=0.;querycpu=0.;times=dict.fromkeys(ARMS,0.)
    for d in data:
        key=d["metadata"]["source"]
        if key.endswith("_6k"):continue
        h=sha(d["context"])
        if h not in graphs:
            t=time.process_time();graphs[h]=Graph(d["context"]);parse+=time.process_time()-t
        g=graphs[h];t=time.process_time()
        for i,q in enumerate(d["questions"]):
            rows.append(dict(source=key,index=i,id=sha(key+":"+str(i)),question_sha256=sha(q),context_sha256=h,**query(g,q,times)))
        querycpu+=time.process_time()-t
    assert len(rows)==600;out.mkdir(parents=True,exist_ok=False)
    raw="".join(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n" for r in rows)
    (out/"predictions.jsonl").write_text(raw)
    manifest=dict(predictions_sha256=sha(raw),rows=len(rows),contexts=sorted(graphs),parse_cpu_s=parse,query_cpu_s=querycpu,arm_path_cpu_s=times,shared_query_cpu_s=querycpu-sum(times.values()),total_cpu_s=time.process_time()-start,
                  cue_sha256=sha(js(CUES)),compiled=sum(r["compiled"] for r in rows))
    (out/"manifest.json").write_text(js(manifest))
def score(source,out):
    start=time.process_time();manifest=json.loads((out/"manifest.json").read_text());raw=(out/"predictions.jsonl").read_bytes();assert sha(raw)==manifest["predictions_sha256"]
    d={r["metadata"]["source"]:r for r in load(source,labels=True)}
    graphs={};rows=[]
    for line in raw.splitlines():
        r=json.loads(line);src=d[r["source"]];q=src["questions"][r["index"]]
        assert sha(q)==r["question_sha256"]
        h=r["context_sha256"]
        if h not in graphs:graphs[h]=Graph(src["context"])
        g=graphs[h];aliases={sha(norm(x)) for x in src["answers"][r["index"]] if isinstance(x,str) and norm(x)}
        rows.append(dict(id=r["id"],source=r["source"],aliases=sorted(aliases),compiled=r["compiled"],ceiling=bool(aliases & {sha(g.edges[i][2]) for i in g.latest.values()}),
                         arms={a:dict(correct=z["answer"] is not None and z["answer"] in aliases,accepted=z["answer"] is not None,sequences=z["sequences"],checks=z["checks"],distinct=z["distinct"],path_count=len(z["paths"]),stale=z["stale"] if z["answer"] is not None else 0) for a,z in r["arms"].items()}))
    def agg(rows):
        groups={}
        for a in ARMS:
            x=[r["arms"][a] for r in rows];co=sum(z["correct"] for z in x);accepted=sum(z["accepted"] for z in x)
            groups[a]=dict(n=len(rows),correct=co,accepted=accepted,wrong=accepted-co,abstained=len(rows)-accepted,
                           precision=co/accepted if accepted else None,sequences=sum(z["sequences"] for z in x),checks=sum(z["checks"] for z in x),
                           stale=sum(z["stale"] for z in x),ambiguity=sum(z["distinct"]>1 for z in x),multiple_paths=sum(z["accepted"] and z["path_count"]>1 for z in x))
        return groups
    groups={k:agg([r for r in rows if r["source"]==k]) for k in sorted({r["source"] for r in rows})}
    sh=agg([r for r in rows if "_sh_" in r["source"]]);mh=agg([r for r in rows if "_mh_" in r["source"]]);allrows=agg(rows)
    a=sh["current"];b=mh["current"];cur=allrows["current"];un=allrows["unordered"]
    report=dict(groups=groups,sh=sh,mh=mh,pooled=allrows,compiled=sum(r["compiled"] for r in rows),ceiling=sum(r["ceiling"] for r in rows),score_cpu_s=time.process_time()-start,arm_path_cpu_s=manifest["arm_path_cpu_s"],shared_query_cpu_s=manifest["shared_query_cpu_s"],
                cpu_per_correct={k:(manifest["arm_path_cpu_s"][k]+manifest["shared_query_cpu_s"])/allrows[k]["correct"] if allrows[k]["correct"] else None for k in ARMS},
                gates=dict(sh=a["accepted"]>=210 and a["correct"]>=.95*a["accepted"],mh=b["accepted"]>=75 and b["correct"]>=.85*b["accepted"],direct=b["correct"]>=mh["direct"]["correct"],
                           order=cur["sequences"]<un["sequences"] or cur["checks"]<un["checks"],stale=cur["stale"]==0))
    (out/"scored.jsonl").write_text("".join(json.dumps(r,sort_keys=True,separators=(",",":"))+"\n" for r in rows));(out/"report.json").write_text(js(report))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare",action="store_true");a=p.parse_args()
    (prepare if a.prepare else score)(a.source,a.output)
