"""Frozen synthetic general-schema report histories with independent count/sum oracle."""
import argparse
import copy
import hashlib
import json
import random
import resource
import sqlite3
import tempfile
import time
from pathlib import Path
from collections import Counter
from runtime import schema_reports as g

SEEDS=(45201,45203,45209,45217,45233,45247,45259,45263)

def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def fixture(seed):
    rng=random.Random(seed)
    s={"table":f"t{seed}","columns":[["site","text"],["state","text"],["units","int"],["amount","int"]]}
    rows=[[a,b,i-2,rng.randrange(-8,9) if i%3 else None]
          for i,(a,b) in enumerate((a,b) for a in ("east","west","north","x' OR 1=1 --") for b in ("new","done","held"))]
    return s,rows
def ref(s,rows,p):
    ci=next(i for i,kv in enumerate(s["columns"]) if kv[0]==p["filter"])
    r=[r for r in rows if r[ci]==p["value"]]
    if p["agg"]=="count":return len(r)
    mi=next(i for i,kv in enumerate(s["columns"]) if kv[0]==p["measure"])
    vals=[x[mi] for x in r if x[mi] is not None]
    return sum(vals) if vals else None
def state(path):
    c=sqlite3.connect(path)
    try:return {t:c.execute("SELECT * FROM "+t+" ORDER BY rowid").fetchall() for t in ("snapshots","source_rows","grants","offers","approvals","reports")}
    finally:c.close()
def packet(task,rev,d,epoch,mode,p):
    return dict(task=task,rev=rev,offer=d,epoch=epoch,mode=mode,plan=p)
def submit(db,b):
    return g.approve(db,b,g.sign(b))
def audit(t):
    assert all(r["value"]==v and r["plan"]==t["plan"] for r,v in zip(t["reports"],t["values"],strict=True))
    assert [r["version"] for r in t["reports"]]==[1,2,3,4,4]
    assert [r["rev"] for r in t["reports"]]==[1,1,1,2,3]
    assert all(digest({k:v for k,v in r.items() if k!="receipt"})==r["receipt"] for r in t["reports"])
    assert len({r["receipt"] for r in t["reports"]})==5 and t["held"]==11
def once():
    start=time.perf_counter();cpu=time.process_time();counts=Counter();trace=[]
    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            s0,r0=fixture(seed)
            targets=[
                dict(filter="site",value="east",agg="count",measure=None),
                dict(filter="site",value="x' OR 1=1 --",agg="count",measure=None),
                dict(filter="state",value="held",agg="sum",measure="units"),
                dict(filter="site",value="west",agg="sum",measure="amount"),
                dict(filter="units",value=-2,agg="sum",measure="amount"),
                dict(filter="state",value="new",agg="count",measure=None),
                dict(filter="state",value="done",agg="sum",measure="amount"),
                dict(filter="units",value=9,agg="count",measure=None)]
            for k,plan in enumerate(targets):
                s=copy.deepcopy(s0);rows=copy.deepcopy(r0);task=f"task-{seed}-{k}";db=Path(tmp)/f"{task}.db"
                all_plans=list(g.catalog(s,rows))
                assert plan in all_plans and len({digest(p) for p in all_plans})==len(all_plans)
                counts["catalog"]+=len(all_plans)
                assert g.install(db,1,s,rows)==digest([s,rows])
                alt=targets[(k+1)%8]
                opts=[plan,alt] if k%2==0 else [alt]
                d=g.open_offer(db,task,1,"fixture query",opts)["digest"]
                b=packet(task,1,d,1,"select" if k%2==0 else "correct",plan)
                counts["listed"]+=int(plan in opts)
                held=0
                assert g.generate(db,task)=={"status":"held"};held+=1
                prior=state(db)
                assert submit(db,b)=={"status":"held"} and state(db)==prior;held+=1
                assert g.set_grant(db,task,True)==1
                prior=state(db)
                none=packet(task,1,d,1,"none",None)
                assert submit(db,none)=={"status":"none"} and state(db)==prior;held+=1
                wrong=dict(b,plan=alt)
                assert g.approve(db,wrong,g.sign(b))=={"status":"held"} and state(db)==prior;held+=1
                invalid=copy.deepcopy(plan);invalid["filter"]="missing"
                assert submit(db,dict(b,mode="correct",plan=invalid))=={"status":"held"} and state(db)==prior;held+=1
                assert submit(db,b)=={"status":"accepted"}
                reports=[];values=[]
                def release():
                    v=ref(s,rows,plan);result=g.generate(db,task)
                    assert result["status"]=="publish";r=result["report"]
                    assert r["value"]==v and r["plan"]==plan and r["schema"]==digest(s) and r["source"]==digest([s,rows]) and g.read(db,task,r)
                    before=state(db);assert g.generate(db,task)==dict(status="reuse",report=r) and state(db)==before
                    reports.append(r);values.append(v);counts["reports"]+=1
                    return r
                first=release()
                g.install(db,2,s,rows)
                assert not g.read(db,task,first);held+=1
                second=release();assert second["value"]==first["value"]
                # Add an exactly matching row; preserve all other data.
                extra=copy.deepcopy(next(r for r in rows if r[[x[0] for x in s["columns"]].index(plan["filter"])]==plan["value"]))
                rows.append(extra);g.install(db,3,s,rows)
                assert not g.read(db,task,second);held+=1
                third=release()
                # Reorder schema and physical row columns. Same logical values, new schema.
                s["columns"].reverse();rows=[r[::-1] for r in rows];g.install(db,4,s,rows)
                assert g.generate(db,task)=={"status":"held"} and not g.read(db,task,third) and submit(db,b)=={"status":"held"};held+=1
                d2=g.open_offer(db,task,2,"fixture query, new schema",[plan])["digest"]
                b2=packet(task,2,d2,1,"select",plan)
                assert submit(db,b2)=={"status":"accepted"}
                fourth=release();assert fourth["value"]==third["value"]
                assert g.set_grant(db,task,False)==2
                assert not g.read(db,task,fourth) and g.generate(db,task)=={"status":"held"};held+=1
                assert g.set_grant(db,task,True)==3
                assert submit(db,b2)=={"status":"held"} and g.generate(db,task)=={"status":"held"};held+=1
                d3=g.open_offer(db,task,3,"authorized again",[plan])["digest"]
                b3=packet(task,3,d3,3,"select",plan);assert submit(db,b3)=={"status":"accepted"}
                fifth=release()
                forged=dict(fifth,value=1000);assert not g.read(db,task,forged);held+=1
                prior=state(db);assert submit(db,b3)=={"status":"replay"} and state(db)==prior
                assert len(prior["approvals"])==3 and len(prior["reports"])==5
                counts["held"]+=held;counts["corrected"]+=1;counts["schema_rebind"]+=1
                trace.append(dict(task=task,plan=plan,values=values,reports=reports,held=held))
    for t in trace:audit(t)
    bad=0
    for mutation in ("value","rev","held"):
        t=copy.deepcopy(trace[0])
        if mutation=="held":t["held"]=0
        else:t["reports"][0][mutation]=-999
        try:audit(t)
        except AssertionError:bad+=1
    return dict(counts=dict(counts),trace=trace,corrupt=bad,wall_s=time.perf_counter()-start,cpu_s=time.process_time()-cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
    p=argparse.ArgumentParser();p.add_argument("out",type=Path);a=p.parse_args()
    x=once();y=once();c=x["counts"]
    x["gates"]={"catalog_and_coverage":c["listed"]==32 and c["corrected"]==64,"live_reports":c["reports"]==320,"holds":c["held"]==704,"rebind":c["schema_rebind"]==64,"independent_controls":x["corrupt"]==3,"repeat":x["trace"]==y["trace"] and x["counts"]==y["counts"]}
    trace=x.pop("trace");y.pop("trace");x.update(trace_digest=digest(trace),repeat=y)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"metrics.json").write_text(json.dumps(x,indent=2,sort_keys=True)+"\n")
    (a.out/"receipts.json").write_text(json.dumps(trace,indent=2,sort_keys=True)+"\n")
    print(json.dumps(x,sort_keys=True))
if __name__=="__main__":main()
