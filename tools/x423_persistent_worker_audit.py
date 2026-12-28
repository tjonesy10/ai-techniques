"""Independent full-history oracle, no worker import or SQL acceptance code."""
import copy
import hashlib
import json
import sys
import time
from pathlib import Path
from benchmarks.persistent_worker.week_fixture import SEEDS,week

def receipt(task,rev,source,scope,metric,value):
    packed=json.dumps([task,rev,source,json.dumps([scope,metric],separators=(",",":")),value],separators=(",",":"))
    return hashlib.sha256(packed.encode()).hexdigest()

def audit(trace):
    counts={k:0 for k in ("publish","reuse","ask","wait")}
    assert len(trace)==len(SEEDS)*7
    for i,seed in enumerate(SEEDS):
        historical=[];published=set();asked=set(); seen_specs=set();source_revs=set()
        for day,events in enumerate(week(seed),1):
            row=trace[i*7+day-1]
            assert (row["seed"],row["day"])==(seed,day)
            if day==5:assert row["crashes"]==1 and row["rollback_counts"]==trace[i*7+day-2]["counts"]
            else:assert row["crashes"]==0 and row["rollback_counts"] is None
            historical.extend(events)
            sources=[e for e in historical if e["op"]=="source"]; latest=max(sources,key=lambda e:e["rev"])
            source_revs.add(latest["rev"])
            tasks=sorted({e["task"] for e in historical if e["op"]=="require"})
            expected=[]
            for task in tasks:
                req=[e for e in historical if e["op"]=="require" and e["task"]==task]
                seen_specs.update((task,e["rev"],e["scope"],e["metric"]) for e in req)
                rev=max(e["rev"] for e in req)
                alternatives={(e["scope"],e["metric"]) for e in req if e["rev"]==rev}
                reason="conflict" if len(alternatives)>1 else "missing_scope" if next(iter(alternatives))[0] is None else None
                if reason:
                    key=(task,rev,reason);decision="wait" if key in asked else "ask";asked.add(key)
                    expected.append(dict(task=task,rev=rev,decision=decision,reason=reason))
                else:
                    scope,metric=next(iter(alternatives));subset=[r for r in latest["rows"] if r[0]==scope]
                    value=len(subset) if metric=="count" else sum(r[1 if metric=="units" else 2] for r in subset)
                    key=(task,rev,latest["rev"],scope,metric);decision="reuse" if key in published else "publish";published.add(key)
                    expected.append(dict(task=task,rev=rev,decision=decision,scope=scope,metric=metric,source_rev=latest["rev"],value=value,receipt=receipt(task,rev,latest["rev"],scope,metric,value)))
                counts[decision]+=1
            assert row["results"]==expected
            assert row["counts"]==dict(events=len(historical),requirements=len(seen_specs),source=len(source_revs),questions=len(asked),reports=len(published),days=day)
            assert row["replay_equal"]
            if day==7:assert row["conflicting_replay_rejected"]
    return counts

def main(path):
    w,c=time.perf_counter(),time.process_time(); trace=json.loads(Path(path).read_text());counts=audit(trace)
    rejected=0
    for field in ("value","decision","receipt","source_rev"):
        d=copy.deepcopy(trace)
        r=next(x for x in d[0]["results"] if x["decision"]=="publish")
        r[field]=None
        try:audit(d)
        except AssertionError:rejected+=1
    gates=[sum(counts.values())==84,counts["ask"]==12,counts["publish"]>0,counts["reuse"]>0,rejected==4]
    print(json.dumps(dict(counts=counts,controls_rejected=rejected,gates=gates,cpu_s=time.process_time()-c,wall_s=time.perf_counter()-w)))
    assert all(gates)
if __name__=="__main__":main(sys.argv[1])
