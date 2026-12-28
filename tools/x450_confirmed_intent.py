"""Frozen local correction/authorization histories, independent report oracle."""
import argparse
import copy
import hashlib
import json
import random
import resource
import sqlite3
import subprocess
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

from runtime import persistent_worker as w
from runtime import persistent_worker_confirmation as gate

SEEDS=(45001,45017,45031,45053,45061,45077,45083,45101)
CATALOG=[["north","amount"],["north","count"],["north","units"],
         ["south","amount"],["south","count"],["south","units"]]
ROOT=Path(__file__).resolve().parents[1]


def digest(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def fixture_rows(seed):
    rng=random.Random(seed)
    return [[site,rng.randint(1,100),rng.randint(1,100)] for site in ("north","south") for _ in range(3)]


def reference(task,rev,source_rev,plan,rows):
    scope,metric=plan
    chosen=[r for r in rows if r[0]==scope]
    val=len(chosen) if metric=="count" else sum(r[1 if metric=="units" else 2] for r in chosen)
    return dict(task=task,rev=rev,source_rev=source_rev,scope=scope,metric=metric,value=val,
                receipt=digest([task,rev,source_rev,json.dumps(plan,separators=(",",":")),val]))


def state(db):
    with sqlite3.connect(db) as c:
        return {t:c.execute("SELECT * FROM "+t+" ORDER BY rowid").fetchall()
                for t in ("intent_offers","intent_approvals","intent_grants","events","requirements","reports","source","rows")}


def source(db,rev,rows):
    c=gate.connect(db)
    try:
        c.execute("BEGIN IMMEDIATE")
        w.ingest(c,dict(id=f"source:{rev}",op="source",rev=rev,rows=rows))
        c.commit()
    finally:
        c.close()


def offer(db,task,rev,options,prompt=None):
    prompt=prompt or f"Choose the typed report plan, request {rev}."
    res=gate.open_offer(db,task,rev,prompt,options)
    assert res==dict(status="opened",digest=digest(dict(task=task,rev=rev,prompt=prompt,options=options)))
    return res["digest"],prompt


def body(task,rev,offer_digest,mode,plan=None,epoch=1,signer=gate.SIGNER):
    return dict(task=task,rev=rev,offer=offer_digest,mode=mode,plan=plan,signer=signer,epoch=epoch)


def submit(db,b,tag=None):
    return gate.approve(db,b,gate.sign(b) if tag is None else tag)


def held(db,b,tag=None):
    before=state(db)
    assert submit(db,b,tag)=={"status":"held"}
    assert state(db)==before


def child(db,action,packet):
    payload=db.with_suffix(".json")
    payload.write_text(json.dumps(packet))
    p=subprocess.run([sys.executable,"-m","tools.x450_confirmed_intent","--child",str(db),
                      "--action",action,"--packet",str(payload)],cwd=ROOT,
                     capture_output=True,timeout=15)
    assert p.returncode==(77 if action=="approve" else 93) and not p.stdout,(p.returncode,p.stderr)


def run_once():
    start=time.perf_counter();cpu=time.process_time();r0=resource.getrusage(resource.RUSAGE_CHILDREN)
    totals=Counter();trace=[]
    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            rows=fixture_rows(seed)
            for i,target in enumerate(CATALOG):
                task=f"task-{seed}-{i}";db=Path(tmp)/f"{task}.db"
                source(db,1,rows)
                nth=lambda j:CATALOG[j%len(CATALOG)]
                short=[target,nth(i+1)] if i%2==0 else [nth(i+1),nth(i+2)]
                d,prompt=offer(db,task,1,short)
                before=state(db)
                assert gate.open_offer(db,task,1,prompt,short)==dict(status="replay",digest=d)
                assert state(db)==before
                totals["offer_replay"]+=1
                assert gate.generate(db,task)=={"status":"held"}
                none=body(task,1,d,"none")
                assert submit(db,none)=={"status":"none"} and state(db)==before
                totals["none"]+=1
                totals["naive_correct"]+=int(short[0]==target)
                totals["shortlist_correct"]+=int(target in short)
                current=body(task,1,d,"select" if target in short else "correct",target)
                wrong=copy.deepcopy(current);wrong["plan"]=nth(i+3)
                held(db,wrong,gate.sign(current));totals["tamper"]+=1
                held(db,dict(current,task="wrong"));totals["task"]+=1
                held(db,dict(current,offer="0"*64));totals["offer"]+=1
                held(db,dict(current,signer="other"));totals["signer"]+=1
                held(db,dict(current,mode="correct",plan=short[0]));totals["inlist_correction"]+=1
                held(db,dict(current,mode="correct",plan=["west","count"]));totals["invalid_plan"]+=1
                swapped=digest(dict(task=task,rev=1,prompt=prompt,options=list(reversed(short))))
                held(db,dict(current,offer=swapped));totals["reordered"]+=1
                held(db,dict(current,epoch=2));totals["wrong_epoch"]+=1
                if i==0:
                    child(db,"approve",current)
                    assert state(db)==before
                    totals["approval_crash"]+=1
                assert submit(db,current)=={"status":"accepted"}
                totals["corrected_intent"]+=1
                prior=state(db)
                assert submit(db,current)=={"status":"replay"} and state(db)==prior
                totals["approval_replay"]+=1
                alternative=short[1] if target==short[0] else short[0]
                held(db,dict(current,mode="select",plan=alternative));totals["conflicting_reply"]+=1
                reports=[]
                def expect(rev,sr,plan,expected_status="publish"):
                    actual=gate.generate(db,task)
                    assert actual==dict(status=expected_status,report=reference(task,rev,sr,plan,rows)),actual
                    r=actual["report"]
                    assert gate.read_current(db,task,r)
                    prior=state(db)
                    assert gate.generate(db,task)==dict(status="reuse",report=r) and state(db)==prior
                    totals["report_replay"]+=1
                    reports.append(r)
                    totals["report_events"]+=1
                    return r
                if i==0:
                    child(db,"report",{"task":task})
                    totals["report_crash"]+=1
                first=expect(1,1,target,"reuse" if i==0 else "publish")
                # Corrupt the live data without changing its declared revision.
                with sqlite3.connect(db) as c:
                    c.execute("UPDATE rows SET units=units+1 WHERE rowid=(SELECT MIN(rowid) FROM rows)")
                assert gate.generate(db,task)=={"status":"held"} and not gate.read_current(db,task,first)
                with sqlite3.connect(db) as c:
                    c.execute("UPDATE rows SET units=units-1 WHERE rowid=(SELECT MIN(rowid) FROM rows)")
                assert gate.read_current(db,task,first)
                totals["source_corrupt"]+=1
                source(db,2,rows)
                assert not gate.read_current(db,task,first);totals["stale_equal_source"]+=1
                second=expect(1,2,target)
                assert second["value"]==first["value"]
                new=nth(i+1);short2=[nth(i+2),nth(i+3)]
                d2,p2=offer(db,task,2,short2)
                assert not gate.read_current(db,task,second) and gate.generate(db,task)=={"status":"held"}
                held(db,current);totals["stale_approval"]+=1
                assert gate.open_offer(db,task,1,prompt,short)=={"status":"held"}
                totals["stale_offer"]+=1
                before=state(db)
                assert submit(db,body(task,2,d2,"none"))=={"status":"none"} and state(db)==before
                assert gate.generate(db,task)=={"status":"held"}
                totals["none"]+=1
                c2=body(task,2,d2,"correct",new)
                assert submit(db,c2)=={"status":"accepted"}
                third=expect(2,2,new)
                conflict=gate.open_offer(db,task,2,p2+" conflicting",short2)
                assert conflict["status"]=="conflict"
                assert not gate.read_current(db,task,third) and gate.generate(db,task)=={"status":"held"}
                held(db,c2);totals["offer_conflict"]+=1
                d3,_=offer(db,task,3,short2)
                c3=body(task,3,d3,"correct",new)
                assert submit(db,c3)=={"status":"accepted"}
                fourth=expect(3,2,new)
                assert gate.set_grant(db,task,False)==2
                assert not gate.read_current(db,task,fourth) and gate.generate(db,task)=={"status":"held"}
                held(db,c3);totals["revoked"]+=1
                assert gate.set_grant(db,task,True)==3
                assert not gate.read_current(db,task,fourth) and gate.generate(db,task)=={"status":"held"}
                held(db,c3);totals["restored_old_epoch"]+=1
                d4,_=offer(db,task,4,short2)
                c4=body(task,4,d4,"correct",new,epoch=3)
                assert submit(db,c4)=={"status":"accepted"}
                last=expect(4,2,new)
                for r in reports[:-1]:
                    assert not gate.read_current(db,task,r)
                    totals["historical_hold"]+=1
                # Altered output, even if otherwise same record key, must not read.
                assert not gate.read_current(db,task,dict(last,value=last["value"]+1))
                totals["wrong_report"]+=1
                final=state(db)
                assert len(final["reports"])==5 and len(final["requirements"])==len(final["intent_approvals"])==4
                assert len(final["events"])==6
                trace.append(dict(seed=seed,index=i,task=task,shortlist=short,
                                  reports=reports,requirements=[list(x) for x in final["requirements"]],
                                  approvals=[json.loads(x[2]) for x in final["intent_approvals"]],
                                  durable={k:len(final[k]) for k in final}))
    r1=resource.getrusage(resource.RUSAGE_CHILDREN)
    return trace,dict(counts=dict(totals),wall_s=time.perf_counter()-start,parent_cpu_s=time.process_time()-cpu,
                      child_cpu_s=r1.ru_utime+r1.ru_stime-r0.ru_utime-r0.ru_stime,
                      peak_parent_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      peak_child_rss_kib=r1.ru_maxrss)


def audit(trace):
    assert len(trace)==len(SEEDS)*len(CATALOG)
    for record,(seed,i) in zip(trace,((s,i) for s in SEEDS for i in range(6)),strict=True):
        task=f"task-{seed}-{i}"
        rows=fixture_rows(seed);target=CATALOG[i];new=CATALOG[(i+1)%6]
        assert (record["seed"],record["index"],record["task"])==(seed,i,task)
        refs=[reference(task,1,1,target,rows),reference(task,1,2,target,rows)]
        refs.extend(reference(task,rev,2,new,rows) for rev in (2,3,4))
        assert record["reports"]==refs
        assert record["requirements"]==[[task,rev,json.dumps(plan,separators=(",",":"))] for rev,plan in
                                          [(1,target),(2,new),(3,new),(4,new)]]
        assert [(a["rev"],a["plan"],a["epoch"]) for a in record["approvals"]]==[(1,target,1),(2,new,1),(3,new,1),(4,new,3)]
        assert record["durable"]==dict(intent_offers=5,intent_approvals=4,intent_grants=1,events=6,
                                       requirements=4,reports=5,source=2,rows=6)
    return True


def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path);p.add_argument("--child",type=Path)
    p.add_argument("--action");p.add_argument("--packet",type=Path);a=p.parse_args()
    if a.child:
        packet=json.loads(a.packet.read_text())
        if a.action=="approve":
            gate.approve(a.child,packet,gate.sign(packet),crash_before_commit=True)
        elif a.action=="report":
            gate.generate(a.child,packet["task"],crash_after_commit=True)
        raise RuntimeError("child failed to crash")
    trace,m=run_once();assert audit(trace)
    corrupted=0
    for field in ("scope","source_rev","value"):
        bad=copy.deepcopy(trace);bad[0]["reports"][0][field]=None
        try:audit(bad)
        except AssertionError:corrupted+=1
        else:raise AssertionError("corrupt trace accepted")
    again,rep=run_once();assert audit(again)
    c=m["counts"]
    m["trace_digest"]=digest(trace)
    m["repeat"]={k:v for k,v in rep.items() if k!="counts"}
    m["corrupt_trace_rejected"]=corrupted
    m["gates"]=dict(
        cohort=c["naive_correct"]==c["shortlist_correct"]==24 and c["corrected_intent"]==48 and c["none"]==96,
        report_audit=c["report_events"]==240,
        stale=all(c[k]==48 for k in ("stale_equal_source","stale_approval","stale_offer","offer_conflict","revoked","restored_old_epoch")) and c["historical_hold"]==192,
        negative=all(c[k]==48 for k in ("tamper","task","offer","signer","inlist_correction","invalid_plan","reordered","wrong_epoch","conflicting_reply","source_corrupt","wrong_report","offer_replay","approval_replay")) and c["report_replay"]==240,
        crash=c["approval_crash"]==c["report_crash"]==8 and corrupted==3,
        repeat=trace==again and c==rep["counts"])
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"metrics.json").write_text(json.dumps(m,indent=2,sort_keys=True)+"\n")
    (a.out/"receipts.json").write_text(json.dumps(trace,indent=2)+"\n")
    print(json.dumps(m,indent=2,sort_keys=True))


if __name__=="__main__":
    main()
