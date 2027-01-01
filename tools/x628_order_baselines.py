"""Fit-only finite-state next-completion prediction; retrospective repair only."""
import bisect
import json
import math
import resource
import statistics
import time
from collections import Counter, defaultdict
from tools.x627_order_prefixes import (ROOT, SELECTED, XES, XSIZE, XMD5, XSHA,
    ACTIVITIES, fetch, identity, audit, parse, partition, cuts, classify,
    read_selected, summarize, examples)

LABELS = tuple(sorted(ACTIVITIES))
ARMS = ("majority","suffix1","suffix2","suffix3","elapsed","gap","both","state")
BINS = tuple(s*1000000 for s in (3600,21600,86400,604800,2592000))

def bucket(us):
    return bisect.bisect_right(BINS,us)

def recurrent(history):
    c=Counter(history)
    return tuple(min(c[a],2) for a in LABELS)

def keys(arm, obs, state):
    depth = {"majority":0,"suffix1":1,"suffix2":2}.get(arm,3)
    suffix=tuple(obs.history[-depth:]) if depth else ()
    out=[]
    if arm=="elapsed": out.append(("elapsed",suffix,bucket(obs.elapsed_us)))
    if arm=="gap": out.append(("gap",suffix,bucket(obs.since_previous_us)))
    if arm=="both": out.append(("both",suffix,bucket(obs.elapsed_us),bucket(obs.since_previous_us)))
    if arm=="state": out.append(("state",suffix,state))
    out.extend(("suffix",suffix[-j:]) for j in range(len(suffix),0,-1))
    return out+[("global",)]

def rows(records, cohort, track_state=True):
    for _,n,events in records:
        if n!=cohort: continue
        counts=[0]*len(LABELS)
        for obs,y in examples(events):
            if track_state:
                k=LABELS.index(obs.history[-1])
                counts[k]=min(2,counts[k]+1)
            yield obs,y,tuple(counts) if track_state else ()

def fit(arm, records):
    table=defaultdict(Counter)
    for obs,y,state in rows(records,"fit",arm=="state"):
        for key in keys(arm,obs,state): table[key][y]+=1
    return dict(table)

def predict(arm,table,obs,state):
    for key in keys(arm,obs,state):
        c=table.get(key,{})
        n=sum(c.values())
        if n>=5 or key==("global",):
            p=tuple((c.get(a,0)+1)/(n+len(LABELS)) for a in LABELS)
            i=max(range(len(p)),key=p.__getitem__)
            return i,p
    raise AssertionError("no global")

def evaluate(arm,table,records):
    return [(predict(arm,table,o,s), LABELS.index(y)) for o,y,s in rows(records,"repair",arm=="state")]

def stats(pred,base):
    good=sum(i==y for (i,p),y in pred)
    conf=[(i,y) for (i,p),y in pred if p[i]>=.9]
    return dict(correct=good,total=len(pred),nll=-sum(math.log(p[y]) for (i,p),y in pred)/len(pred),
        high_conf=len(conf),high_conf_errors=sum(i!=y for i,y in conf),
        wins=sum(i==y and j!=z for ((i,p),y),((j,q),z) in zip(pred,base)),
        losses=sum(i!=y and j==z for ((i,p),y),((j,q),z) in zip(pred,base)))

def main():
    start,cpu=time.monotonic(),time.process_time()
    r=dict(gates=[False]*6,assessment_sequences_captured=0,raw_rows_published=0)
    try:
        prev,chron,prefix=(json.loads((ROOT/f"runs/X{x}-dev-001/receipt.json").read_text()) for x in (626,625,627))
        raw=fetch(XES,XSIZE); r["source"]=identity(raw)
        r["gates"][0]=r["source"]==dict(bytes=XSIZE,md5=XMD5,sha256=XSHA)
        if not r["gates"][0]: raise ValueError("identity")
        cases=parse(raw); p=partition(cases)
        r["gates"][1]=all(chron["gates"]) and all(prev["gates"]) and audit(raw)==chron["audit"] and all(p[k]==prev[k] for k in p)
        if not r["gates"][1]: raise ValueError("cohort")
        a,b=cuts(cases)
        selected={key:n for key,c in cases.items() if (n:=classify(c,a,b)) in SELECTED}
        records=list(read_selected(raw,cases,selected))
        counts,ok=summarize(records)
        r["gates"][2]=all(prefix["gates"]) and ok and counts==prefix["counts"]
        if not r["gates"][2]: raise ValueError("prefix")
        tables={}; fits={}
        for arm in ARMS:
            t=time.process_time(); tables[arm]=fit(arm,records); fits[arm]=time.process_time()-t
        timings={a:[] for a in ARMS}; preds={}
        repeated=True
        for rep in range(5):
            for arm in ARMS[rep:]+ARMS[:rep]:
                t=time.process_time(); pred=evaluate(arm,tables[arm],records); timings[arm].append(time.process_time()-t)
                if arm in preds: repeated &= preds[arm]==pred
                else: preds[arm]=pred
        base=preds["suffix3"]
        r["gates"][3]=all(len(v)==10211 and all(len(p)==8 and abs(sum(p)-1)<1e-12 and min(p)>0 and 0<=i<8 and 0<=y<8 for (i,p),y in v) for v in preds.values())
        r["arms"]={}
        independent=True
        for arm,v in preds.items():
            z=stats(v,base)
            independent &= z["correct"]==sum(LABELS[i]==LABELS[y] for (i,_),y in v)
            independent &= z["correct"]-stats(base,base)["correct"]==z["wins"]-z["losses"]
            z.update(fit_cpu_s=fits[arm],median_cpu_s=statistics.median(timings[arm]),cpu_repeats=timings[arm],keys=len(tables[arm]))
            z["cpu_per_correct"]=z["median_cpu_s"]/max(1,z["correct"])
            r["arms"][arm]=z
        r["gates"][4]=independent and all(s==recurrent(o.history) for n in SELECTED for o,_,s in rows(records,n))
        r["gates"][5]=repeated
        b=r["arms"]["suffix3"]
        elig=[a for a in ARMS[4:] if (z:=r["arms"][a])["correct"]-b["correct"]>=math.ceil(.01*10211) and z["nll"]<=b["nll"] and z["cpu_per_correct"]<=2*b["cpu_per_correct"]]
        r["eligible"]=elig
        r["selected"]=min(elig,key=lambda a:(-r["arms"][a]["correct"],r["arms"][a]["nll"],ARMS.index(a))) if elig else "suffix3"
    except (ValueError,KeyError,OSError) as e:
        r["hold_reason"]=type(e).__name__
    r.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    r["admission"]="REPAIR_ONLY" if all(r["gates"]) and r["cpu_s"]<=60 and r["wall_s"]<=120 else "HOLD"
    print(json.dumps(r,indent=2))

if __name__=="__main__": main()
