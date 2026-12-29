"""Independent reader, character-run interpreter and SQLite receipt auditor."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sqlite3
import time
import resource
from tools.audit_x479_pbe import interpret,sha

POLICIES=("active","hash","short","full")
GROUPS={"City","Log","Phrase","Rating","State","Song","Url","UserAgent","ZipCode"}

def load_tasks(root,cohort):
    groups=GROUPS if cohort=="test" else {"BillingCode"}
    for p in sorted((root/"Transformation.Text").iterdir()):
        if p.name.split(".")[0] not in groups:
            continue
        meta=json.loads((p/"meta.json").read_text())
        fs=meta.get("Features")
        if meta.get("Synthetic") is True and fs and not set(fs)-{"Casing","Concatenation","Substring"}:
            yield p

def split(path):
    e=json.loads((path/"spec.json").read_text())["Examples"]
    pairs=[(tuple(x["Input"]),x["Output"]) for x in e]
    if any(not isinstance(y,str) or len(r) not in range(1,5) or
           any(not isinstance(x,str) or len(x)>128 for x in r) for r,y in pairs):
        return None,"shape"
    rows=sorted({r for r,y in pairs},key=lambda r:(sha(r),r))
    if any(len({y for r,y in pairs if r==x})>1 for x in rows):
        return None,"conflict"
    if len(rows)<7 or len(rows)>128:
        return None,"size"
    pool_n=min(8,(len(rows)-3)//2)
    ordered=[(x,next(y for r,y in pairs if r==x)) for x in rows]
    return (ordered[:3],ordered[3:3+pool_n],ordered[3+pool_n:]),None

def value(p,row):
    return None if p is None else interpret(p,row)

def choose(policy,progs,remain):
    if policy in ("hash","full"):
        return remain[0]
    def key(x):
        length=sum(len(s) for s in x)
        if policy=="short":
            return (length,sha(x),x)
        v=[value(p,x) for p in progs]
        multiplicities=[sum(a==b for b in v) for a in v]
        return (max(multiplicities,default=0),sum(multiplicities),length,sha(x),x)
    return sorted(remain,key=key)[0]

def validate_candidates(ps,obs):
    assert len(ps)<=32
    keys=[json.dumps(p,sort_keys=True) for p in ps]
    assert len(keys)==len(set(keys))
    for p in ps:
        assert len(p)<=4
        assert all(value(p,x)==y for x,y in obs)

def evaluate(ps,test,predictions):
    c=Counter()
    assert len(test)==len(predictions)
    for (r,y),actual in zip(test,predictions):
        outputs=[value(p,r) for p in ps]
        v=outputs[0] if outputs else None
        consensus=v if len(outputs)>=2 and v is not None and outputs.count(v)==len(outputs) else None
        assert actual==[v,consensus]
        for k,a in (("best",v),("consensus",consensus)):
            c[k+"_correct"]+=int(a==y)
            c[k+"_wrong"]+=int(a is not None and a!=y)
            c[k+"_held"]+=int(a is None)
        c["candidate_ceiling"]+=int(y in outputs)
    for k in ("best","consensus"):
        c[k+"_task_exact"]+=int(c[k+"_correct"]==len(test))
    return c

def audit_task(path,receipt,db):
    data,why=split(path)
    assert receipt["task"]==path.name
    if data is None:
        assert receipt["excluded"]==why
        return Counter({"excluded_"+why:1}),{},0
    d,p,t=data
    assert receipt["demo_sha"]==sha(d)
    assert receipt["pool_sha"]==sha([r for r,y in p])
    assert receipt["test_input_sha"]==sha([r for r,y in t])
    c=Counter(tasks=1,query_pool=len(p),test_rows=len(t))
    initial=receipt["initial_candidates"]
    validate_candidates(initial,d)
    counts={"initial":evaluate(initial,t,receipt["initial_predictions"])}
    checks=0
    for policy in POLICIES:
        labels=dict(p);remain=list(labels);obs=list(d)
        r=receipt["policies"][policy]; events=r["events"]
        assert len(events)==1+(len(p) if policy=="full" else min(2,len(p)))
        key=path.name+":"+policy
        rows=db.execute("SELECT revision,evidence,program,bank,token FROM versions WHERE skill=? ORDER BY revision",(key,)).fetchall()
        assert len(rows)==len(events)
        pc=Counter();prev=None
        for i,(event,stored) in enumerate(zip(events,rows)):
            ps=event["candidates"]
            assert event["revision"]==i+1
            if i==0:
                assert ps==initial and event["query"] is None
            else:
                q=tuple(event["query"])
                assert q==choose(policy,prev,remain)
                remain.remove(q)
                label=labels[q]
                contradicted=bool(prev and value(prev[0],q)!=label)
                surviving=sum(value(p0,q)==label for p0 in prev)
                assert event["contradicted_best"]==contradicted and event["surviving"]==surviving
                obs.append((q,label))
                pc.update(queries=1,contradicted_best=int(contradicted),
                          old_pool_survivors=surviving,old_pool_size=len(prev),
                          candidate_changed=int((prev[0] if prev else None)!=(ps[0] if ps else None)),
                          empty_after_query=int(not ps))
                assert event["checks"]==[True]*5
                pc.update(current_ok=1,stale_rejected=1,corrupt_rejected=1,stale_write_rejected=1,reopen_ok=1)
                checks+=5
            validate_candidates(ps,obs)
            program=json.dumps(ps[0] if ps else None,ensure_ascii=False,sort_keys=True,separators=(",",":"))
            assert event["evidence"]==sha(obs)
            assert len(event["bank"])==64
            assert event["token"]==sha([key,i+1,event["evidence"],program,event["bank"]])
            assert stored==(i+1,event["evidence"],program,event["bank"],event["token"])
            if i>0:
                assert event["token"]!=events[i-1]["token"]
            prev=ps
        pc.update(evaluate(prev,t,r["predictions"]));counts[policy]=pc
    return c,counts,checks

def audit(root,cohort,receipt_path,dbpath):
    t=time.process_time(); receipts=json.loads(receipt_path.read_text())
    db=sqlite3.connect(f"file:{dbpath}?mode=ro",uri=True)
    paths=list(load_tasks(root,cohort))
    assert [p.name for p in paths]==[r["task"] for r in receipts]
    totals=Counter(); counts={p:Counter() for p in ("initial",*POLICIES)}
    rejected=checks=0
    for path,r in zip(paths,receipts):
        c,cs,cc=audit_task(path,r,db);totals.update(c);checks+=cc
        for policy,count in cs.items(): counts[policy].update(count)
        if r.get("excluded"):continue
        for fault in ("query","output","token","checks"):
            m=deepcopy(r)
            if fault=="query":m["policies"]["active"]["events"][1]["query"]=["__invalid__"]
            elif fault=="output":m["policies"]["active"]["predictions"][0][0]="__corrupt_output__"
            elif fault=="token":m["policies"]["active"]["events"][-1]["token"]="0"*64
            elif fault=="checks":m["policies"]["active"]["events"][1]["checks"][1]=False
            try:audit_task(path,m,db)
            except AssertionError:rejected+=1
            else:raise AssertionError("corrupted receipt accepted")
    dbrows=db.execute("SELECT count(*) FROM versions").fetchone()[0]
    assert dbrows==4*totals["tasks"]+sum(counts[p]["queries"] for p in POLICIES)
    db.close()
    return {"counts":totals,"policies":counts,"registry_checks":checks,"registry_rows":dbrows,
            "mutants_rejected":rejected,"receipt_sha256":sha(receipts),
            "cpu_s":time.process_time()-t,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path);p.add_argument("cohort",choices=("dev","test"))
    p.add_argument("receipts",type=Path);p.add_argument("db",type=Path)
    a=p.parse_args()
    print(json.dumps(audit(a.source,a.cohort,a.receipts,a.db),sort_keys=True,indent=2))
