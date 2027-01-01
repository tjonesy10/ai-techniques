"""Transfer X649 publication boundary to actual W0 source/event projection."""
import json,select,sqlite3,subprocess,sys,tempfile,time
from pathlib import Path
from contextlib import closing
from benchmarks.persistent_worker.week_fixture import SEEDS,week
from runtime import persistent_worker as worker
from tools.x642_split_release import BASE,observe
from tools.x439_live_report_audit import Oracle
from runtime.verified.adapters import report_source_fixture as adapter,generation_effect_fixture as gen,workflow_generation_fixture as wf,split_generation_release_fixture as split

MODES=("intact","projection","coherent","missing_event")
EXTRA=("stale","unrelated","revoked","bypass","crash_before","publisher_first")
GOOD={"intact","unrelated","crash_before","publisher_first"}

def alter(s,report,mode,timeout=8):
    with closing(split.open_existing(s,timeout)) as db:
        db.execute("BEGIN IMMEDIATE")
        if mode in ("projection","coherent"):
            db.execute("UPDATE rows SET units=units+1 WHERE rowid=1")
            db.execute("UPDATE rows SET units=units-1 WHERE rowid=2")
            rows=[list(x) for x in db.execute("SELECT site,units,amount FROM rows ORDER BY rowid")]
            db.execute("UPDATE source SET digest=? WHERE version=?",(worker.hash_of(rows),report["source_rev"]))
            if mode=="coherent":
                for key,body in db.execute("SELECT id,body FROM events").fetchall():
                    e=json.loads(body)
                    if e["op"]=="source":
                        e["rows"]=rows;db.execute("UPDATE events SET body=? WHERE id=?",(worker.canon(e),key))
        elif mode=="missing_event":
            for key,body in db.execute("SELECT id,body FROM events").fetchall():
                e=json.loads(body)
                if e["op"]=="require" and e["task"]==report["task"]:db.execute("DELETE FROM events WHERE id=?",(key,))
        else:raise ValueError(mode)
        db.execute("COMMIT")

def scenario(folder,seed,task,arm,mode,evaluator,gate):
    s,p,l=(folder/n for n in ("source.db","provider.db","local.db"))
    events=week(seed)[0];reports=worker.run_day(s,1,events)
    assert reports==Oracle().day(events)
    report={k:next(x for x in reports if x["task"]==task)[k] for k in adapter.FIELDS}
    bound=arm=="bound"
    with closing(gen.connect(s)) as db:identity,initial_digest=adapter.material(db,report,bound)
    request=adapter.request_for(identity)
    k=wf.provision(p,evaluator,BASE,request,2,True,True)
    split.provision(l,p,k);adapter.provision(l,k,identity)
    assert wf.admit(p,k,evaluator,BASE,request,2)=="admitted"
    assert gen.advance(p,k,0,gate)=="dispatch" and gen.endpoint(p,k,1)=="committed"
    evidence=observe(p,k,1)
    exits=0;conflict=False;replay=None
    def pub():return adapter.publish(s,l,p,k,gate,evidence,report,bound,timeout=.5)
    def child(crash):
        return subprocess.Popen([sys.executable,"-m","tools.x650_atomic_report_provenance","--child",str(s),str(l),str(p),k,gate,worker.canon(report),crash],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    if mode in MODES[1:]:alter(s,report,mode)
    if mode=="stale":
        rows=events[0]["rows"]
        worker.run_day(s,2,[dict(id="new-source",op="source",rev=2,rows=rows)])
    if mode=="unrelated":
        worker.run_day(s,2,[dict(id="new-unrelated",op="require",task="revenue",rev=2,scope="north",metric="amount")])
    if mode=="revoked":
        with closing(gen.connect(p)) as db:db.execute("UPDATE authority SET read_ok=0")
    if mode=="bypass":out=split.publish(l,p,k,1,gate,evidence)
    elif mode=="crash_before":
        proc=child("before");o,e=proc.communicate(timeout=15);assert (proc.returncode,o,e)==(94,"","")
        exits=1
        with closing(gen.connect(l)) as db:
            for table in ("published","claim_source_receipt"):assert db.execute(f"SELECT count(*) FROM {table}").fetchone()==(0,)
        out=pub();replay=pub();assert replay=="replay"
    elif mode=="publisher_first":
        proc=child("race")
        try:
            assert select.select([proc.stdout],[],[],10)[0] and proc.stdout.readline().strip()=="locked"
            try:alter(s,report,"coherent",timeout=0)
            except sqlite3.OperationalError as e:
                assert e.sqlite_errorcode==sqlite3.SQLITE_BUSY;conflict=True
            assert conflict
            o,e=proc.communicate("continue\n",timeout=15);assert (proc.returncode,o.strip(),e)==(0,"first","")
            out=o.strip()
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        alter(s,report,"coherent");replay=pub();assert replay=="hold_source"
    else:out=pub()
    expected="first" if arm=="projection" or mode in GOOD else "hold" if mode=="revoked" else "hold_source"
    assert out==expected,(seed,task,arm,mode,out,expected)
    published=expected=="first"
    with closing(gen.connect(l)) as db,closing(gen.connect(p)) as provider,closing(gen.connect(s)) as src:
        assert db.execute("SELECT count(*) FROM published").fetchone()==(int(published),)
        if published:
            if arm=="projection":
                _,published_digest=adapter.material(src,report,False)
            else:published_digest=initial_digest
            assert db.execute("SELECT k,intent,generation,source_digest FROM claim_source_receipt").fetchall()==[(k,identity,report["source_rev"],published_digest)]
        else:assert db.execute("SELECT count(*) FROM claim_source_receipt").fetchone()==(0,)
        assert provider.execute("SELECT count(*) FROM releases").fetchone()==(0,)
        for conn in (db,provider,src):
            assert conn.execute("PRAGMA integrity_check").fetchone()==("ok",)
            assert conn.execute("PRAGMA foreign_key_check").fetchall()==[]
    return dict(seed=seed,task=task,arm=arm,mode=mode,out=out,replay=replay,published=published,exits=exits,contention=conflict,identity=identity,report=report)

def main(evaluator,gate):
    start=time.monotonic();rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            for task in ("volume","orders"):
                for arm,modes in (("projection",MODES),("bound",MODES+EXTRA)):
                    for mode in modes:
                        folder=Path(tmp)/f"{seed}-{task}-{arm}-{mode}";folder.mkdir()
                        rows.append(scenario(folder,seed,task,arm,mode,evaluator,gate))
    p=[r for r in rows if r["arm"]=="projection"];b=[r for r in rows if r["arm"]=="bound"]
    assert len(rows)==112 and sum(r["published"] for r in p)==sum(r["published"] for r in b)==32
    assert sum(r["exits"] for r in b)==8 and sum(r["contention"] for r in b)==8
    print(json.dumps(dict(backend="actual_compiled_rust",cases=len(rows),rows=rows,wall_s=time.monotonic()-start),sort_keys=True),flush=True)

if __name__=="__main__":
    if sys.argv[1]=="--child":
        _,_,s,l,p,k,gate,encoded,mode=sys.argv
        def barrier():
            print("locked",flush=True);assert input()=="continue"
        print(adapter.publish(s,l,p,k,gate,observe(p,k,1),json.loads(encoded),True,mode if mode!="race" else "",locked=barrier if mode=="race" else None),flush=True)
    else:main(*sys.argv[1:])
