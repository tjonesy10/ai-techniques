"""Actual local two-file publication and exit/replay tests, with materialized oracle."""
import json,resource,subprocess,sys,tempfile,time
from pathlib import Path
from contextlib import closing
from runtime.verified.adapters import generation_effect_fixture as gen
from runtime.verified.adapters import split_generation_release_fixture as split
from runtime.verified.adapters import workflow_generation_fixture as wf
from tools.x641_generation_receipt import independent_tag

CASES=("first","race","crash_before","crash_after","crash_then_revoke","revoked",
       "revision_changed","missing","forged","old_generation","wrong_pin","direct_release",
       "pending","no_admission","read_after_revoke")
SEEDS=(642,643,644)
SUCCESS={"first","race","crash_before","crash_after","direct_release","read_after_revoke","crash_then_revoke"}
BASE=Path("runtime/verified/fixtures/onboarding.ir").read_bytes().replace(b"1 10 6 100",b"1 10 6 6")

def observe(provider,k,g):
    with closing(gen.connect(provider)) as p:return p.execute("SELECT issuer,k,generation,revision,payload,status,tag FROM terminal_receipts WHERE k=? AND generation=?",(k,g)).fetchone()

def child(local,provider,k,g,gate,crash=""):
    return subprocess.Popen([sys.executable,"-m","tools.x642_split_release","--child",str(local),str(provider),k,str(g),gate,crash],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

def finish(p,exitcode=0):
    o,e=p.communicate(timeout=20)
    assert p.returncode==exitcode and not e,(p.returncode,o,e)
    return o.strip()

def scenario(folder,seed,case,evaluator,gate):
    provider=folder/f"{seed}-{case}-provider.db";local=folder/f"{seed}-{case}-local.db"
    request=f"run{seed} tenant1 supplier task7 1 fake-v1 deterministic-v1 fixture-v1 complete act 1 1 1 1 0 0\n".encode()
    k=wf.provision(provider,evaluator,BASE,request,2,True,True)
    split.provision(local,provider,k)
    def change(path,sql):
        with closing(gen.connect(path)) as db:db.execute(sql)
    def pub(g,r):return split.publish(local,provider,k,g,gate,r)
    if case=="no_admission":
        assert gen.advance(provider,k,0,gate)=="hold_admission" and pub(0,None)=="hold"
    else:
        assert wf.admit(provider,k,evaluator,BASE,request,2)=="admitted"
        assert gen.advance(provider,k,0,gate)=="dispatch"
        if case=="pending":assert pub(1,None)=="hold"
        elif case=="old_generation":
            assert gen.endpoint(provider,k,1,True)=="aborted"
            r=observe(provider,k,1)
            assert gen.advance(provider,k,1,gate,evidence=r)=="retry"
            assert gen.endpoint(provider,k,2)=="committed"
            assert pub(1,r)=="stale" and pub(2,r)=="hold"
        else:
            assert gen.endpoint(provider,k,1)=="committed"
            r=observe(provider,k,1);assert r[-1]==independent_tag(r)
            if case=="first":assert pub(1,r)=="first" and pub(1,r)=="replay"
            elif case=="race":
                a=child(local,provider,k,1,gate);b=child(local,provider,k,1,gate)
                assert sorted([finish(a),finish(b)])==["first","replay"]
            elif case in ("crash_before","crash_after","crash_then_revoke"):
                before=case=="crash_before"
                assert finish(child(local,provider,k,1,gate,"before" if before else "after"),94 if before else 95)==""
                with closing(gen.connect(local)) as db:assert db.execute("SELECT count(*) FROM published").fetchone()==(0 if before else 1,)
                if case=="crash_then_revoke":
                    change(provider,"UPDATE authority SET read_ok=0");assert pub(1,r)=="hold"
                else:assert pub(1,r)==("first" if before else "replay")
            elif case=="revoked":
                change(provider,"UPDATE authority SET read_ok=0");assert pub(1,r)=="hold"
            elif case=="revision_changed":
                change(provider,"UPDATE authority SET revision=2");assert pub(1,r)=="hold"
            elif case=="missing":assert pub(1,None)=="hold"
            elif case=="forged":assert pub(1,(*r[:6],"0"*64))=="hold"
            elif case=="wrong_pin":
                change(local,"DROP TRIGGER bind_update");change(local,"UPDATE binding SET payload='wrong'")
                assert pub(1,r)=="hold"
            elif case=="direct_release":
                assert gen.advance(provider,k,1,gate,evidence=r)=="hold_split"
                assert pub(1,r)=="first" and gen.advance(provider,k,1,gate,evidence=r)=="hold_split"
            elif case=="read_after_revoke":
                assert pub(1,r)=="first"
                change(provider,"UPDATE authority SET read_ok=0")
                assert pub(1,r)=="hold"
            else:raise ValueError(case)
    with closing(gen.connect(provider)) as p, closing(gen.connect(local)) as l:
        job=p.execute("SELECT payload,revision,generation,released,split_release FROM job").fetchone()
        payload,rev,g,released,mode=job
        expect_g=0 if case=="no_admission" else 2 if case=="old_generation" else 1
        expect_effect=int(case not in ("no_admission","pending"))
        expect_release=int(case in SUCCESS)
        attempts=p.execute("SELECT generation,revision,payload,status FROM attempts ORDER BY generation").fetchall()
        expected_status=[] if case=="no_admission" else ["pending"] if case=="pending" else ["aborted","committed"] if case=="old_generation" else ["committed"]
        assert (g,released,mode)==(expect_g,0,1)
        assert [a[3] for a in attempts]==expected_status and all(a[:3]==(i,rev,payload) for i,a in enumerate(attempts,1))
        effects=p.execute("SELECT generation,revision,payload,commit_revision,commit_write FROM effects").fetchall()
        assert len(effects)==expect_effect and all(e==(g,rev,payload,rev,1) for e in effects)
        assert p.execute("SELECT count(*) FROM releases").fetchone()==(0,)
        pubs=l.execute("SELECT k,generation,revision,payload,tag,read_revision FROM published").fetchall()
        assert len(pubs)==expect_release
        if pubs:assert pubs==[(k,g,rev,payload,observe(provider,k,g)[-1],rev)]
        for db in (p,l):
            assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
            assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
    return dict(seed=seed,case=case,generation=g,effects=len(effects),publications=len(pubs),provider_releases=0)

def main(evaluator,gate):
    start=time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:rows=[scenario(Path(tmp),s,c,evaluator,gate) for s in SEEDS for c in CASES]
    print(json.dumps(dict(backend="actual_compiled_rust",cases=len(rows),rows=rows,wall_s=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),sort_keys=True),flush=True)
if __name__=="__main__":
    if sys.argv[1]=="--child":
        _,_,local,provider,k,g,gate,crash=sys.argv
        print(split.publish(local,provider,k,int(g),gate,observe(provider,k,int(g)),crash),flush=True)
    else:main(*sys.argv[1:])
