"""Bounded source retrieval; ranks see only question strings and raw context."""
import collections
import datetime
import hashlib
import json
import math
import random
import re
import sys
import time
from pathlib import Path
from tools.x546_dialogue_text_receipts import PIN, SENTINEL, prepare
from runtime.persistent_worker import hash_of

ARMS=("current","pooled","rrf","anchor")
STOP=set("the a an of to in is was were are be been being it its this that these those he she they him her them his their you your i we our and or but for from on at by with what which who whom whose when where why how did do does had has have can could would should will as about".split())

def tokens(s):
    return set(re.findall(r"[^\W_]+",s.casefold()))-STOP

def windows(text):
    if len(text)<384:
        return [(0,len(text))]
    return [(a,a+384) for a in sorted(set(range(0,len(text)-383,192))|{len(text)-384})]

class Index:
    def __init__(self,text):
        self.w=windows(text)
        rows=[re.findall(r"[^\W_]+",text[a:b].casefold()) for a,b in self.w]
        self.tf=[collections.Counter(x) for x in rows]
        self.length=[len(x) for x in rows]
        self.mean=max(1,sum(self.length)/len(rows))
        df=collections.Counter(t for row in self.tf for t in row)
        self.idf={t:math.log1p((len(rows)-n+.5)/(n+.5)) for t,n in df.items()}
    def scores(self,q):
        return [sum(self.idf.get(t,0)*2.2*row[t]/(row[t]+1.2*(.25+.75*n/self.mean))
                    for t in sorted(q) if row[t]) for row,n in zip(self.tf,self.length)]
    def rank(self,s):
        return sorted(range(len(s)),key=lambda i:(-s[i],i))

def normalize(s):
    m=max(s)
    return [v/m if m else 0 for v in s]

def propose(text,questions,arm):
    idx=Index(text);history=[];previous=None;output=[]
    for q in questions:
        cur=tokens(q);s=idx.scores(cur);r=idx.rank(s)
        if not history or arm=="current":
            chosen=r
        elif arm=="pooled":
            chosen=idx.rank(idx.scores(cur.union(*history[-2:])))
        elif arm=="rrf":
            prior=idx.rank(idx.scores(history[-1]))
            a={i:k for k,i in enumerate(r)};b={i:k for k,i in enumerate(prior)}
            chosen=idx.rank([1/(10+a[i])+.5/(10+b[i]) for i in range(len(s))])
        elif arm=="anchor":
            p=normalize(idx.scores(cur.union(*history[-2:])))
            chosen=idx.rank([x+.35*y+.25/(1+abs(idx.w[i][0]-idx.w[previous][0])/192)
                             for i,(x,y) in enumerate(zip(normalize(s),p))])
        else:raise ValueError(arm)
        output.append(tuple(idx.w[i] for i in chosen[:3]))
        previous=r[0];history.append(cur)
    return output

def qualifies(context,q):
    answers=q["answers"]+[q["orig_answer"]]
    coords={(a["answer_start"],a["answer_start"]+len(a["text"]),a["text"]) for a in answers}
    if len(coords)!=1:return "unsupported",None
    a,b,t=next(iter(coords))
    if type(a)!=int or a<0 or not t or context[a:b]!=t:return "unsupported",None
    if t=="CANNOTANSWER":return "no_answer",None
    if b>len(context)-len(SENTINEL):return "unsupported",None
    return "positive",(a,b,t)

def covered(span,intervals):
    a,b=span;front=a
    for lo,hi in sorted(intervals):
        if lo<=front<hi:front=hi
    return front>=b

def selected(data):
    old,_=prepare(data)
    pids={x[0] for x in old}
    excluded={p["title"].strip().casefold() for p in data if any(x["id"] in pids for x in p["paragraphs"])}
    candidates={}
    for p in data:
        title=p["title"].strip().casefold()
        if title in excluded or title in candidates:continue
        for x in p["paragraphs"]:
            c=x["context"]
            if len(x["qas"])>=4 and c.endswith(SENTINEL) and 384<=len(c)-len(SENTINEL)<=60000:
                candidates[title]=x;break
    out=[(k,candidates[k]) for k in sorted(candidates,key=lambda t:hashlib.sha256(("X547:"+t).encode()).hexdigest())[:120]]
    assert not set(k for k,_ in out)&excluded
    return out,len(excluded)

def replay(docs,reverse=False):
    start=time.process_time();wall=time.perf_counter()
    counts={arm:collections.Counter() for arm in ARMS};cpu=collections.Counter()
    labels=collections.Counter();traces=[];groups=[];checks=0
    for title,p in reversed(docs) if reverse else docs:
        raw=p["context"];text=raw[:-len(SENTINEL)]
        qs=[q["question"] for q in p["qas"]]
        allp={}
        for arm in ARMS:
            t=time.process_time();allp[arm]=propose(text,qs,arm);cpu[arm]+=time.process_time()-t
        history=set();group=collections.Counter()
        for i,q in enumerate(p["qas"]):
            first=i==0
            if first:assert len({allp[a][i] for a in ARMS})==1
            assert len({len(allp[a][i]) for a in ARMS})==1
            kind,span=qualifies(raw,q);labels[kind]+=1
            if kind=="positive":
                lo,hi,value=span
                assert text[lo:hi]==value
                scope="first" if first else "later"
                labels[scope]+=1;group[scope]+=1
                if not first:labels["repeat" if value in history else "novel"]+=1
            for arm in ARMS:
                c=counts[arm]; w=allp[arm][i]
                assert len(set(w))==len(w) and all(0<=a<b<=len(text) for a,b in w)
                assert sum(b-a for a,b in w)<=1152
                c["bytes"]+=sum(b-a for a,b in w);c["turns"]+=1
                if kind=="positive":
                    hit=covered((lo,hi),w)
                    chars=set().union(*(range(a,b) for a,b in w))
                    assert hit==all(k in chars for k in range(lo,hi))
                    checks+=1;c[scope]+=hit;group[arm+":"+scope]+=hit
                    if not first:c["repeat" if value in history else "novel"]+=hit
                traces.append((title,q["id"],arm,w))
            if kind=="positive":history.add(value)
        groups.append((title,dict(group)))
    return dict(counts={a:dict(c) for a,c in counts.items()},labels=dict(labels),
                checked=checks,digest=hash_of(sorted(traces)),groups=sorted(groups),
                cpu=dict(cpu),total_cpu=time.process_time()-start,wall=time.perf_counter()-wall)

def main(source,dest):
    started=datetime.datetime.now(datetime.timezone.utc).isoformat()
    setup=time.process_time();raw=Path(source).read_bytes()
    assert hashlib.sha256(raw).hexdigest()==PIN
    docs,excluded=selected(json.loads(raw)["data"]);setup=time.process_time()-setup
    a,b=replay(docs),replay(docs,True)
    n=a["labels"]["later"];hits={x:a["counts"][x]["later"] for x in ARMS}
    strongest=max(ARMS[:-1],key=lambda x:hits[x])
    qualifying=[x for x in ARMS[:-1] if hits[x]>=.9*hits["anchor"]]
    comparator=min(qualifying,key=lambda x:a["cpu"][x]/max(1,hits[x])) if qualifying else strongest
    rng=random.Random(547);deltas=[]
    for _ in range(2000):
        g=[rng.choice(a["groups"])[1] for _ in docs]
        deltas.append(sum(x.get("anchor:later",0)-x.get(strongest+":later",0) for x in g)/max(1,sum(x.get("later",0) for x in g)))
    deltas.sort();ci=[deltas[50],deltas[1950]]
    ratio=(a["cpu"]["anchor"]/max(1,hits["anchor"]))/(a["cpu"][comparator]/max(1,hits[comparator]))
    adoption=min((hits["anchor"]-hits[x])/n for x in ARMS[:-1])>=.05 and ratio<=1.25 and ci[0]>0
    gates=[len(docs)==120 and excluded==24,all(c["turns"]==sum(a["labels"][k] for k in ("positive","no_answer","unsupported") if k in a["labels"]) for c in a["counts"].values()),
           a["labels"]["positive"]==a["labels"]["first"]+n,
           a["checked"]==4*a["labels"]["positive"],
           len({c.get("first",0) for c in a["counts"].values()})==1,
           all(a[k]==b[k] for k in ("counts","labels","checked","digest","groups")) and max(a["wall"],b["wall"])<=180]
    for r in (a,b):r.pop("groups")
    out=dict(started_at=started,completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
             source_sha256=PIN,docs=len(docs),excluded_titles=excluded,setup_cpu=setup,
             forward=a,reverse=b,gates=gates,strongest=strongest,cost_comparator=comparator,
             paired_ci=ci,cost_ratio=ratio,adoption=adoption)
    Path(dest).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n");print(json.dumps(out,indent=2))

if __name__=="__main__":main(*sys.argv[1:])
