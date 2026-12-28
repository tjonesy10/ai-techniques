"""Actual integrated W0 and authenticated current-report release, independent oracle."""
import argparse,copy,hashlib,hmac,json,pathlib,resource,sqlite3,subprocess,sys,tempfile,time
from collections import Counter
from benchmarks.persistent_worker.week_fixture import SEEDS,week
from runtime import persistent_worker as worker
from runtime.verified.adapters import authenticated_receipt_fixture as auth
from runtime.verified.adapters import live_report_fixture as adapter
ROOT=pathlib.Path(__file__).resolve().parents[1]
ALL_SEEDS=(*SEEDS,9337,10709,17981,24013)
GATE=None
ANALYTICS=None

def packed(x):return json.dumps(x,sort_keys=True,separators=(",",":"))
def digest(x):return hashlib.sha256(packed(x).encode()).hexdigest()
def plan(r):return packed([r["scope"],r["metric"]])
def report_key(r):return (r["task"],r["rev"],r["source_rev"],plan(r))
def report_hash(r):return digest([*report_key(r),r["value"]])
def tag(fields):
    p,s,k,d,e=fields
    return hmac.new(b"public-fixture-key-one",b"ai-techniques/receipt/v1\x00"+b"".join(x.to_bytes(8,"big") for x in (p,s,k))+bytes.fromhex(d)+e.to_bytes(8,"big"),hashlib.sha256).hexdigest()

class Oracle:
    def __init__(self):
        self.events=[];self.asked=set();self.published=set()
    def day(self,events):
        self.events+=events
        source=max((e for e in self.events if e["op"]=="source"),key=lambda e:e["rev"])
        out=[]
        for task in sorted({e["task"] for e in self.events if e["op"]=="require"}):
            reqs=[e for e in self.events if e["op"]=="require" and e["task"]==task]
            rev=max(e["rev"] for e in reqs)
            specs={(e["scope"],e["metric"]) for e in reqs if e["rev"]==rev}
            reason="conflict" if len(specs)!=1 else "missing_scope" if next(iter(specs))[0] is None else None
            if reason:
                key=(task,rev,reason);out.append(dict(task=task,rev=rev,decision="wait" if key in self.asked else "ask",reason=reason));self.asked.add(key)
                continue
            scope,metric=next(iter(specs))
            selected=[x for x in source["rows"] if x[0]==scope]
            value=len(selected) if metric=="count" else sum(x[1 if metric=="units" else 2] for x in selected) if selected else None
            r=dict(task=task,rev=rev,source_rev=source["rev"],scope=scope,metric=metric,value=value)
            key=report_key(r);r["decision"]="reuse" if key in self.published else "publish";self.published.add(key)
            r["receipt"]=report_hash(r);out.append(r)
        return out

def state(local):
    with sqlite3.connect(local) as c:return c.execute("SELECT * FROM settled ORDER BY k").fetchall()
def init(provider,local):
    p=worker.connect(provider);l=auth.connect(local)
    p.executescript(auth.PROVIDER);l.executescript(auth.LOCAL)
    p.execute("CREATE TABLE report_observation(provider int,effect int,payload blob,PRIMARY KEY(provider,effect))")
    auth.immutable(p,"observed");auth.immutable(p,"report_observation")
    auth.immutable(l,"dispatch");auth.immutable(l,"settled")
    for i in (1,2,3):p.execute("INSERT INTO policy VALUES(1,?,1)",(i,))
    p.close();l.close()

def admit(provider,local,k,r,payload=None):
    scope={"volume":1,"revenue":2,"orders":3}[r["task"]]
    payload=adapter.report_payload(r) if payload is None else payload
    fields=(1,scope,k,hashlib.sha256(payload).hexdigest(),k)
    rec=(*fields,tag(fields))
    p=auth.connect(provider);l=auth.connect(local)
    p.execute("BEGIN IMMEDIATE");l.execute("BEGIN IMMEDIATE")
    p.execute("INSERT INTO observed VALUES(?,?,?,?,?,?)",rec)
    p.execute("INSERT INTO report_observation VALUES(1,?,?)",(k,payload))
    rev=p.execute("SELECT rev FROM policy WHERE provider=1 AND scope=?",(scope,)).fetchone()[0]
    p.execute("INSERT INTO grants VALUES(1,?,?,1,?,1)",(scope,k,rev))
    l.execute("INSERT INTO dispatch VALUES(?,?,?,?)",rec[:4])
    l.commit();p.commit();l.close();p.close()
    return rec,payload
def policy(provider,scope,rev,allow):
    p=auth.connect(provider);p.execute("BEGIN IMMEDIATE")
    p.execute("UPDATE policy SET rev=? WHERE provider=1 AND scope=?",(rev,scope))
    p.execute("UPDATE grants SET rev=?,allowed=? WHERE provider=1 AND scope=?",(rev,int(allow),scope));p.commit();p.close()

def release(provider,local,rec,payload,hook=None,crash=False):
    return adapter.release(local,provider,GATE,rec,payload,hook,crash)

def verify(actual,status,rec=None,first=None,rev=None):
    expected={"status":status}
    if status in ("first","replay"):expected.update(receipt=list(rec),first_read_rev=first,release_read_rev=rev)
    assert actual==expected,(actual.get("status"),status)

def raw_state(provider):
    with sqlite3.connect(provider) as c:
        return [c.execute("SELECT * FROM "+t+" ORDER BY rowid").fetchall() for t in ("events","requirements","source","rows","reports","questions","days")]

def mutate(provider,sql,args=()):
    with sqlite3.connect(provider) as c:c.execute(sql,args)

def run_once():
    begin=time.perf_counter();cpu=time.process_time();child=resource.getrusage(resource.RUSAGE_CHILDREN)
    totals=Counter();traces=[]
    with tempfile.TemporaryDirectory() as root:
        for si,seed in enumerate(ALL_SEEDS):
            base=pathlib.Path(root)/str(seed);base.mkdir();local=base/"local.db";provider=base/"provider.db";init(provider,local)
            oracle=Oracle();genuine={};settled={};nextkey=0;policy_rev={1:1,2:1,3:1}
            def register(row,payload=None):
                nonlocal nextkey
                nextkey+=1
                return admit(provider,local,nextkey,row,payload)
            for day,events in enumerate(week(seed),1):
                expected=oracle.day(events)
                if day==5:
                    before=raw_state(provider);fn=base/"input.json";fn.write_text(packed(events))
                    process=subprocess.run([sys.executable,"-m","runtime.persistent_worker",str(provider),str(day),str(fn),"--gate",str(ANALYTICS),"--crash"],capture_output=True,timeout=15)
                    assert process.returncode==77 and raw_state(provider)==before
                    totals["worker_crashes"]+=1
                results=worker.run_day(provider,day,events,gate=ANALYTICS)
                assert results==expected
                totals.update(x["decision"] for x in results);totals["decisions"]+=len(results)
                current={x["task"]:x for x in expected if x["decision"] in ("publish","reuse")}
                for r in results:
                    if r["decision"]!="publish":continue
                    rec,payload=register(r);genuine[report_key(r)]=(copy.deepcopy(r),rec,payload)
                    before=state(local);orig=raw_state(provider)
                    bad=copy.deepcopy(r);bad["value"]=(r["value"] or 0)+1;bad["receipt"]=report_hash(bad)
                    wrong_payload=adapter.report_payload(bad)
                    verify(release(provider,local,rec,wrong_payload),"invalid_semantics")
                    assert state(local)==before;totals["tampered"]+=1
                    # Introduce a faulty but authenticated provider report record, not a new event.
                    wr,wp=register(bad)
                    mutate(provider,"UPDATE reports SET value=?,receipt=? WHERE task=? AND rev=? AND source_rev=? AND plan=?",(bad["value"],bad["receipt"],*report_key(r)))
                    verify(release(provider,local,wr,wp),"invalid_semantics");assert state(local)==before
                    mutate(provider,"UPDATE reports SET value=?,receipt=? WHERE task=? AND rev=? AND source_rev=? AND plan=?",(r["value"],r["receipt"],*report_key(r)))
                    totals["wrong_stored"]+=1
                    dr,dp=register(r,payload[:-1]+b',"rev":1}')
                    verify(release(provider,local,dr,dp),"invalid_semantics");assert state(local)==before;totals["duplicate"]+=1
                    mutate(provider,"UPDATE rows SET units=units+1 WHERE rowid=(SELECT MIN(rowid) FROM rows)")
                    verify(release(provider,local,rec,payload),"invalid_semantics");assert state(local)==before
                    mutate(provider,"UPDATE rows SET units=units-1 WHERE rowid=(SELECT MIN(rowid) FROM rows)")
                    assert raw_state(provider)==orig;totals["source_corrupt"]+=1
                daily=[]
                for key,(r,rec,payload) in genuine.items():
                    now=current.get(r["task"]);active=now is not None and report_key(now)==key
                    before=state(local);ident=rec[2];scope=rec[1];rev=policy_rev[scope]
                    if not active:
                        verify(release(provider,local,rec,payload),"invalid_semantics")
                        assert state(local)==before;totals["stale"]+=1
                        totals["stale_equal_value"]+=int(now is not None and now["value"]==r["value"])
                        daily.append([ident,"stale"]);continue
                    expected_status="replay" if ident in settled else "first"
                    expected_first=settled.get(ident,rev)
                    if day==1 and not settled and si<4:
                        fn=base/"child.json";fn.write_text(packed({"receipt":rec,"payload":payload.hex()}))
                        p=subprocess.run([sys.executable,"-m","tools.x439_live_report_audit","--gate",str(GATE),"--analytics",str(ANALYTICS),"--child",str(base)],cwd=ROOT,capture_output=True,timeout=15)
                        assert p.returncode==93 and not p.stdout
                        totals["receipt_crashes"]+=1
                        settled[ident]=expected_first
                        expected_status="replay"
                        totals["first"]+=1
                    busy=[]
                    def probe():
                        c=sqlite3.connect(provider,timeout=0,isolation_level=None)
                        try:c.execute("BEGIN IMMEDIATE")
                        except sqlite3.OperationalError as exc:
                            assert exc.sqlite_errorcode==sqlite3.SQLITE_BUSY;busy.append(True)
                        finally:c.close()
                    hook=probe if day==1 and not any(x[1]=="active" for x in daily) else None
                    actual=release(provider,local,rec,payload,hook)
                    verify(actual,expected_status,rec,expected_first,rev)
                    totals[expected_status]+=1
                    if hook:assert busy==[True];totals["busy"]+=1
                    settled[ident]=expected_first
                    if day==1 and not any(x[1]=="active" for x in daily):
                        policy(provider,scope,2,False);policy_rev[scope]=2
                        verify(release(provider,local,rec,payload),"hold_read")
                        policy(provider,scope,3,True);policy_rev[scope]=3
                        verify(release(provider,local,rec,payload),"replay",rec,expected_first,3);totals["revocations"]+=1
                    daily.append([ident,"active",expected_first])
                expected_rows=sorted([(*rec,settled[rec[2]]) for _,rec,_ in genuine.values() if rec[2] in settled],key=lambda r:r[2])
                assert state(local)==expected_rows
                traces.append(dict(seed=seed,day=day,outcomes=results,release=daily,settled=[list(x) for x in state(local)]))
            assert len(genuine)==12
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(trace=traces,counts=dict(totals),wall_s=time.perf_counter()-begin,parent_cpu_s=time.process_time()-cpu,child_cpu_s=end.ru_utime+end.ru_stime-child.ru_utime-child.ru_stime)

def audit_trace(trace):
    # Rebuild all expected receipt identities and lifecycles from the fixture,
    # not observed gate outputs or the producer's report/observation tables.
    assert len(trace)==len(ALL_SEEDS)*7
    i=0
    for seed in ALL_SEEDS:
        oracle=Oracle();known={};settled={};key_seq=0;revoked_scope=None
        for day,events in enumerate(week(seed),1):
            actual=trace[i];i+=1;out=oracle.day(events)
            assert (actual["seed"],actual["day"],actual["outcomes"])==(seed,day,out)
            current={report_key(r) for r in out if r["decision"] in ("publish","reuse")}
            for r in out:
                if r["decision"]!="publish":continue
                key_seq+=1
                payload=packed({k:v for k,v in r.items() if k!="decision"}).encode()
                scope={"volume":1,"revenue":2,"orders":3}[r["task"]]
                fields=(1,scope,key_seq,hashlib.sha256(payload).hexdigest(),key_seq)
                known[report_key(r)]=(*fields,tag(fields))
                key_seq+=2 # two separate signed mutation observations
            discharge=[]
            for k,rec in known.items():
                if k not in current:discharge.append([rec[2],"stale"]);continue
                if rec[2] not in settled:
                    first=3 if revoked_scope==rec[1] else 1
                    settled[rec[2]]=list(rec)+[first]
                discharge.append([rec[2],"active",settled[rec[2]][-1]])
                if day==1 and revoked_scope is None:revoked_scope=rec[1]
            assert actual["release"]==discharge
            assert actual["settled"]==[settled[x] for x in sorted(settled)]
    return True

def controls(trace):
    for change in ("value","source_rev","receipt"):
        altered=copy.deepcopy(trace)
        r=next(x for x in altered[0]["outcomes"] if x["decision"]=="publish");r[change]=None
        try:audit_trace(altered)
        except AssertionError:continue
        raise AssertionError("corrupt trace accepted")
    return 3

def main():
    global GATE,ANALYTICS
    p=argparse.ArgumentParser();p.add_argument("--gate",required=True,type=pathlib.Path);p.add_argument("--analytics",required=True,type=pathlib.Path);p.add_argument("--out",type=pathlib.Path);p.add_argument("--child",type=pathlib.Path);a=p.parse_args()
    GATE=a.gate.resolve();ANALYTICS=a.analytics.resolve()
    if a.child:
        d=json.loads((a.child/"child.json").read_text());release(a.child/"provider.db",a.child/"local.db",d["receipt"],bytes.fromhex(d["payload"]),crash=True)
        raise AssertionError("no crash")
    r=run_once();r2=run_once();c=r["counts"];trace=r.pop("trace");t2=r2.pop("trace")
    assert audit_trace(trace) and audit_trace(t2)
    r["trace_sha256"]=digest(trace);r["repeat_wall_s"]=r2["wall_s"];r["controls"]=controls(trace)
    r["gates"]={"census":c["decisions"]==168 and c["publish"]==96 and c["reuse"]==48 and c.get("ask",0)+c.get("wait",0)==24,
                "current_history":c["first"]==96 and c["replay"]>=48 and c["stale"]>0,
                "mutations":sum(c[k] for k in ["tampered","wrong_stored","duplicate","source_corrupt"])==384,
                "authority_lock":c["revocations"]==c["busy"]==8,
                "crash":c["worker_crashes"]==8 and c["receipt_crashes"]==4,
                "repeat":trace==t2 and c==r2["counts"] and r["controls"]==3 and max(r["wall_s"],r2["wall_s"])<=180}
    a.out.mkdir(parents=True,exist_ok=True);(a.out/"metrics.json").write_text(json.dumps(r,indent=2,sort_keys=True)+"\n");print(json.dumps(r))
if __name__=="__main__":main()
