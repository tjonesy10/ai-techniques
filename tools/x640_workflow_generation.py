"""Actual Rust evaluator + gate with independently specified SQLite outcomes."""
import hashlib,json,resource,sys,tempfile,time
from pathlib import Path
from runtime.verified.adapters import workflow_generation_fixture as workflow
from runtime.verified.adapters import generation_effect_fixture as generation

CASES=("approved","no_admission","incomplete","deny","verification","wrong_identity",
       "changed_graph","changed_request","pre_revoke","pre_revision","late_revision",
       "fake_completion","retry_cap","corrupt_job","corrupt_attempt")
SEEDS=(640,641,642)
BASE=Path("runtime/verified/fixtures/onboarding.ir").read_bytes()
def scenario(db,seed,case,evaluator,gate):
    graph=BASE.replace(b"1 10 6 100",b"1 10 6 6") if case!="fake_completion" else BASE.replace(b"1 10 6 100",b"1 10 7 100")
    request=f"run{seed} tenant1 supplier task7 1 fake-v1 deterministic-v1 fixture-v1 complete act 1 1 1 1 0 0\n".encode()
    if case=="incomplete":request=request.replace(b"complete act",b"missing act")
    if case=="deny":request=request.replace(b"1 1 1 1 0 0",b"1 0 1 1 0 0")
    if case=="verification":request=request.replace(b"1 1 1 1 0 0",b"0 1 1 1 0 0")
    if case=="wrong_identity":request=request.replace(b"task7",b"task8")
    if case=="fake_completion":request=request.replace(b"1 1 1 1 0 0",b"1 1 1 1 1 1")
    k=workflow.provision(db,evaluator,graph,request,2)
    def change(sql):
        with generation.connect(db) as c:c.execute(sql)
    def a(g):return generation.advance(db,k,g,gate)
    def e(g,abort=False):return generation.endpoint(db,k,g,abort)
    def admit(gr=graph,req=request):return workflow.admit(db,k,evaluator,gr,req,2)
    expected_admission="not_eligible"
    if case=="no_admission":out="not_called";expected_admission=out
    elif case=="changed_graph":out=admit(graph.replace(b"node a observe",b"node z observe").replace(b"retrieve a",b"retrieve z").replace(b"propose a b",b"propose z b"));expected_admission="conflict"
    elif case=="changed_request":out=admit(req=request.replace(b"complete act",b"missing act"));expected_admission="conflict"
    else:
        if case=="pre_revoke":change("UPDATE authority SET write_ok=0")
        if case=="pre_revision":change("UPDATE authority SET revision=2")
        out=admit()
        if case in ("pre_revoke","pre_revision"):expected_admission="hold"
        elif case in ("approved","late_revision","retry_cap","corrupt_job","corrupt_attempt"):expected_admission="admitted"
    if out!=expected_admission:
        with generation.connect(db) as c:
            traces=c.execute("SELECT trace FROM runs").fetchall() if c.execute("SELECT 1 FROM sqlite_master WHERE name='runs'").fetchone() else []
        raise AssertionError((seed,case,out,expected_admission,traces))
    if case=="approved":
        assert admit()=="replay" and a(0)=="dispatch" and e(1)=="committed" and a(1)=="release" and a(1)=="hold"
    elif case=="late_revision":
        assert a(0)=="dispatch";change("UPDATE authority SET revision=2")
        assert e(1)=="aborted" and a(1)=="hold"
    elif case=="retry_cap":
        assert a(0)=="dispatch" and e(1,True)=="aborted" and a(1)=="retry" and e(2,True)=="aborted" and a(2)=="hold"
    elif case=="corrupt_attempt":
        assert a(0)=="dispatch";change("UPDATE attempts SET payload='wrong'")
        assert e(1)=="hold_admission" and a(1)=="hold"
    elif case=="corrupt_job":
        change("UPDATE job SET cap=3");assert a(0)=="hold_admission" and e(1)=="hold_admission"
    else:assert a(0)=="hold_admission" and e(1)=="hold_admission"
    # Independent outcome oracle inspects DB rather than adapter returns.
    expected={"approved":(1,1,("committed",),1,1),"late_revision":(1,1,("aborted",),0,0),
              "retry_cap":(1,2,("aborted","aborted"),0,0),"corrupt_job":(1,0,(),0,0),"corrupt_attempt":(1,1,("pending",),0,0)}.get(case,(0,0,(),0,0))
    with generation.connect(db) as c:
        payload,rev,cap,gen,released,req=c.execute("SELECT payload,revision,cap,generation,released,requires_admission FROM job").fetchone()
        admit_rows=c.execute("SELECT k,payload,revision,cap FROM admissions").fetchall()
        attempts=c.execute("SELECT k,generation,revision,payload,status FROM attempts ORDER BY generation").fetchall()
        effects=c.execute("SELECT k,generation,revision,payload,commit_revision,commit_write FROM effects").fetchall()
        releases=c.execute("SELECT k,generation,revision,payload,release_revision,release_read FROM releases").fetchall()
        result=(len(admit_rows),gen,tuple(row[4] for row in attempts),len(effects),len(releases))
        assert result==expected and req==1 and rev==1 and released==expected[-1]
        fp=hashlib.sha256(Path(evaluator).read_bytes()).digest()
        digest=hashlib.sha256(b"workflow-generation/v1\0"+len(graph).to_bytes(8,"big")+graph+len(request).to_bytes(8,"big")+request+fp+b"\x02").hexdigest()
        assert payload==digest and cap==(3 if case=="corrupt_job" else 2)
        assert all(row==(k,digest,1,2) for row in admit_rows)
        assert all(row[:4]==(k,i,1,"wrong" if case=="corrupt_attempt" else digest) for i,row in enumerate(attempts,1))
        assert all(row==(k,1,1,digest,1,1) for row in effects+releases)
        has_runs=c.execute("SELECT 1 FROM sqlite_master WHERE name='runs'").fetchone()
        traces=c.execute("SELECT trace FROM runs").fetchall() if has_runs else []
        if case in ("no_admission","changed_graph","changed_request"):assert traces==[]
        else:
            assert len(traces)==1
            parts=traces[0][0].decode().strip().split("\t")
            if case=="fake_completion":assert parts[1:3]==["done","Completed"],parts
            elif case in ("approved","pre_revoke","pre_revision","late_revision","retry_cap","corrupt_job","corrupt_attempt"):
                assert parts[1:7]==["budget","Approved","6","4","6","Some(Act)"],parts
        assert c.execute("PRAGMA integrity_check").fetchone()==("ok",)
    return {"seed":seed,"case":case,"admission":out,"admissions":result[0],"generation":gen,"statuses":list(result[2]),"effects":result[3],"releases":result[4]}
def main(evaluator,gate):
    started=time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        rows=[scenario(Path(tmp)/f"{seed}-{case}.db",seed,case,evaluator,gate) for seed in SEEDS for case in CASES]
    print(json.dumps({"backend":"actual_compiled_rust","cases":len(rows),"rows":rows,
        "wall_s":time.monotonic()-started,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True),flush=True)
if __name__=="__main__":main(*sys.argv[1:])
