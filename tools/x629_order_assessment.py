"""Prediction-only freeze. No assessment target/prediction comparisons."""
import hashlib
import json
import resource
import statistics
import time
from tools.x627_order_prefixes import (
    ROOT, SELECTED, XES, XSIZE, XMD5, XSHA, fetch, identity, audit, parse,
    partition, cuts, classify, read_selected, summarize, Observation, micros)
from tools.x628_order_baselines import LABELS, ARMS, fit, predict

FIXED=ARMS[:4]
N="assessment"

def frame(digest, value):
    b=json.dumps(value,separators=(",",":"),ensure_ascii=True).encode("ascii")
    digest.update(len(b).to_bytes(4,"big")+b)

def table_commitments(tables):
    result={}
    for arm in FIXED:
        d=hashlib.sha256()
        for key,c in sorted(tables[arm].items()):
            frame(d,[key,[c[a] for a in LABELS]])
        result[arm]=d.hexdigest()
    return result

def observations(events):
    history=[]
    first=previous=None
    for a,t in events[:-1]:
        if a not in LABELS or (previous is not None and t<=previous):
            raise ValueError("invalid observed completion")
        if first is None: first=t
        history.append(a)
        yield Observation(tuple(history),micros(t-first),micros(t-previous) if previous is not None else 0)
        previous=t

def assessment_inputs(records):
    seen=set()
    for key,n,events in records:
        if n!=N or key in seen or not events:
            raise ValueError("assessment boundary")
        seen.add(key)
        for i,o in enumerate(observations(events),1):
            yield key,i,o

def input_commitment(records):
    d=hashlib.sha256(); seen=set(); count=0; total_events=0; reference=True
    for key,n,events in records:
        if n!=N or key in seen or not events: raise ValueError("assessment boundary")
        seen.add(key); total_events+=len(events)
        for i,o in enumerate(observations(events),1):
            acts,ts=zip(*events[:i])
            reference &= (acts==o.history and micros(ts[-1]-ts[0])==o.elapsed_us
                and (micros(ts[-1]-ts[-2]) if i>1 else 0)==o.since_previous_us)
            frame(d,[key.hex(),i,o.history,o.elapsed_us,o.since_previous_us])
            count+=1
    return dict(cases=len(seen),events=total_events,opportunities=count,
                membership_sha256=hashlib.sha256(b"".join(sorted(seen))).hexdigest(),
                input_sha256=d.hexdigest(),reference_agreement=reference)

def predictions(arm,table,records):
    # No target is yielded or passed to predict. This is also the later evaluator interface.
    for key,i,o in assessment_inputs(records):
        j,p=predict(arm,table,o,())
        if len(p)!=len(LABELS) or min(p)<=0 or abs(sum(p)-1)>1e-12 or not 0<=j<len(LABELS):
            raise ValueError("invalid probability")
        yield key,i,j,p

def prediction_commitment(rows):
    d=hashlib.sha256(); count=conf=0
    for key,i,j,p in rows:
        frame(d,[key.hex(),i,j,[x.hex() for x in p]])
        count+=1; conf+=p[j]>=.9
    return dict(prediction_sha256=d.hexdigest(),count=count,high_confidence=conf)

def load_admitted():
    receipts={x:json.loads((ROOT/f"runs/X{x}-dev-001/receipt.json").read_text()) for x in (625,626,627,628)}
    r=dict(gates=[False]*6)
    raw=fetch(XES,XSIZE); r["source"]=identity(raw)
    r["gates"][0]=(r["source"]==dict(bytes=XSIZE,md5=XMD5,sha256=XSHA) and all(receipts[625]["gates"]) and audit(raw)==receipts[625]["audit"])
    if not r["gates"][0]: return r,None,None,None
    cases=parse(raw); p=partition(cases)
    r["gates"][1]=all(receipts[626]["gates"]) and all(p[k]==receipts[626][k] for k in p)
    if not r["gates"][1]: return r,None,None,None
    a,b=cuts(cases); membership={k:classify(c,a,b) for k,c in cases.items()}
    dev=list(read_selected(raw,cases,{k:n for k,n in membership.items() if n in SELECTED}))
    counts,ok=summarize(dev); x=receipts[628]
    r["gates"][2]=(all(receipts[627]["gates"]) and ok and counts==receipts[627]["counts"]
        and all(x["gates"]) and x["selected"]=="suffix3" and x["eligible"]==[] and x["admission"]=="REPAIR_ONLY")
    if not r["gates"][2]: return r,None,None,None
    t=time.process_time()
    tables={arm:fit(arm,dev) for arm in FIXED}
    r["fit_cpu_s"]=time.process_time()-t
    r["table_commitments"]=table_commitments(tables)
    r["table_keys"]={arm:len(tables[arm]) for arm in FIXED}
    r["fit_counts_match"]=all(sum(tables[arm][("global",)].values())==31646 and len(tables[arm])==x["arms"][arm]["keys"] for arm in FIXED)
    assess=list(read_selected(raw,cases,{k:n for k,n in membership.items() if n==N}))
    r["input"]=input_commitment(assess)
    z=p["cohorts"][N]
    r["gates"][3]=all(r["input"][k]==z[k] for k in ("cases","events","membership_sha256")) and r["input"]["opportunities"]==10735 and r["input"]["reference_agreement"]
    return r,tables,assess,p

def main():
    start,cpu=time.monotonic(),time.process_time()
    r=dict(gates=[False]*6)
    try:
        r,tables,assess,_=load_admitted()
        if all(r["gates"][:4]):
            timings={a:[] for a in FIXED}; summary={}; replay=True
            for rep in range(5):
                k=rep%len(FIXED)
                for arm in FIXED[k:]+FIXED[:k]:
                    t=time.process_time()
                    z=prediction_commitment(predictions(arm,tables[arm],assess))
                    timings[arm].append(time.process_time()-t)
                    if arm in summary: replay &= summary[arm]==z
                    else: summary[arm]=z
            r["prediction_commitments"]=summary
            r["prediction_cpu_repeats"]=timings
            r["median_cpu_s"]={a:statistics.median(t) for a,t in timings.items()}
            r["gates"][4]=r["fit_counts_match"] and all(z["count"]==10735 for z in summary.values())
            r["gates"][5]=replay and input_commitment(assess)==r["input"] and table_commitments(tables)==r["table_commitments"]
    except (ValueError,KeyError,OSError) as e:
        r["hold_reason"]=type(e).__name__
    r.update(cpu_s=time.process_time()-cpu,wall_s=time.monotonic()-start,
             peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
             scores=0,raw_rows_published=0,raw_predictions_published=0)
    r["admission"]="PREDICTIONS_FROZEN" if all(r["gates"]) and r["cpu_s"]<=60 and r["wall_s"]<=120 else "HOLD"
    print(json.dumps(r,indent=2))

if __name__=="__main__": main()
