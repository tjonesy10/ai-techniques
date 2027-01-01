"""Frozen synthetic generation terminal receipt checks; actual evaluator and effect gate."""
import hashlib,hmac,json,resource,sqlite3,struct,sys,tempfile,time
from pathlib import Path
from contextlib import closing
from runtime.verified.adapters import generation_effect_fixture as gen
from runtime.verified.adapters import workflow_generation_fixture as wf
from runtime.verified.adapters import generation_receipt_fixture as receipt

CASES=("correct","retry","missing_commit","missing_abort","forged","wrong_payload",
       "wrong_revision","wrong_issuer","wrong_job","wrong_status","stale_generation",
       "malformed","read_revoked","write_revoked","revision_changed","missing_observation",
       "pending_signed","terminal_mutation")
SEEDS=(641,642,643)
# Frozen independent expected materialized state: generation, statuses, effects, releases, receipts.
EXPECTED={c:(1,("committed",),1,0,1) for c in CASES}
EXPECTED.update(correct=(1,("committed",),1,1,1),retry=(2,("aborted","committed"),1,1,2),
    missing_abort=(1,("aborted",),0,0,1),stale_generation=(2,("aborted","committed"),1,0,2),
    write_revoked=(1,("aborted",),0,0,1),missing_observation=(1,("committed",),1,0,0),
    pending_signed=(1,("pending",),0,0,0),terminal_mutation=(1,("committed",),1,1,1))
BASE=Path("runtime/verified/fixtures/onboarding.ir").read_bytes().replace(b"1 10 6 100",b"1 10 6 6")

def independent_tag(row):
    issuer,key,g,rev,payload,status=row[:6]
    # Independently compose the explicit wire encoding, without calling the adapter codec.
    b=key.encode()
    material=b"ai-techniques/generation-terminal/v1\0"+issuer.to_bytes(8,"big")+len(b).to_bytes(8,"big")+b+g.to_bytes(8,"big")+rev.to_bytes(8,"big")+bytes.fromhex(payload)+{"aborted":b"A","committed":b"C"}[status]
    return hmac.digest({1:b"public-X641-issuer-one",2:b"public-X641-issuer-two"}[issuer],material,"sha256").hex()

def scenario(path,seed,case,evaluator,gate):
    request=f"run{seed} tenant1 supplier task7 1 fake-v1 deterministic-v1 fixture-v1 complete act 1 1 1 1 0 0\n".encode()
    k=wf.provision(path,evaluator,BASE,request,2,True);assert wf.admit(path,k,evaluator,BASE,request,2)=="admitted"
    def a(g,e=None): return gen.advance(path,k,g,gate,evidence=e)
    def end(g,abort=False): return gen.endpoint(path,k,g,abort)
    def read(g):
        with closing(gen.connect(path)) as db:
            return db.execute("SELECT issuer,k,generation,revision,payload,status,tag FROM terminal_receipts WHERE k=? AND generation=?",(k,g)).fetchone()
    def change(sql):
        with closing(gen.connect(path)) as db:db.execute(sql)
    def signed(fields):return (*fields,independent_tag(fields))
    assert a(0)=="dispatch"
    if case=="pending_signed":
        with closing(gen.connect(path)) as db: payload=db.execute("SELECT payload FROM job").fetchone()[0]
        assert a(1,signed((1,k,1,1,payload,"committed")))=="hold"
    else:
        aborted=case in ("retry","missing_abort","stale_generation","write_revoked")
        assert end(1,aborted)==("aborted" if aborted else "committed")
        r=read(1); assert r[-1]==independent_tag(r)
        if case in ("retry","stale_generation"):
            assert a(1,r)=="retry" and end(2)=="committed"
            assert a(1,r)=="stale"
            assert a(2,read(2) if case=="retry" else r)==("release" if case=="retry" else "hold")
        elif case=="correct":
            assert end(1)=="committed" and read(1)==r
            assert a(1,r)=="release" and a(1,r)=="hold"
        elif case=="terminal_mutation":
            for sql in ("UPDATE terminal_receipts SET status='aborted'","DELETE FROM terminal_receipts","UPDATE job SET requires_auth=0"):
                try: change(sql)
                except sqlite3.IntegrityError:pass
                else:raise AssertionError(sql)
            assert read(1)==r and a(1,r)=="release"
        else:
            evidence=r
            if case in ("missing_commit","missing_abort"):evidence=None
            elif case=="forged":evidence=(*r[:6],"0"*64)
            elif case=="malformed":evidence=(*r[:6],b"x")
            elif case in ("wrong_payload","wrong_revision","wrong_issuer","wrong_job","wrong_status"):
                index,value={"wrong_payload":(4,"a"*64),"wrong_revision":(3,2),"wrong_issuer":(0,2),"wrong_job":(1,k+"-other"),"wrong_status":(5,"aborted")}[case]
                fields=list(r[:6]);fields[index]=value;evidence=signed(tuple(fields))
            elif case=="read_revoked":change("UPDATE authority SET read_ok=0")
            elif case=="write_revoked":change("UPDATE authority SET write_ok=0")
            elif case=="revision_changed":change("UPDATE authority SET revision=2")
            elif case=="missing_observation":
                # Trusted DB corruption control, not an available caller action.
                change("DROP TRIGGER immutable_terminal_delete");change("DELETE FROM terminal_receipts")
            else:raise ValueError(case)
            assert a(1,evidence)=="hold"
    with closing(gen.connect(path)) as db:
        payload,rev,g,released,required=db.execute("SELECT payload,revision,generation,released,requires_auth FROM job").fetchone()
        attempts=db.execute("SELECT generation,revision,payload,status FROM attempts ORDER BY generation").fetchall()
        effects=db.execute("SELECT generation,revision,payload,commit_revision,commit_write FROM effects").fetchall()
        releases=db.execute("SELECT generation,revision,payload,release_revision,release_read FROM releases").fetchall()
        rr=db.execute("SELECT issuer,k,generation,revision,payload,status,tag FROM terminal_receipts ORDER BY generation").fetchall()
        actual=(g,tuple(x[3] for x in attempts),len(effects),len(releases),len(rr));assert actual==EXPECTED[case],(case,actual)
        assert released==len(releases) and required==1 and rev==1
        assert all(x[:3]==(i,rev,payload) for i,x in enumerate(attempts,1))
        for x in rr:
            assert x[:6]==(1,k,x[2],rev,payload,attempts[x[2]-1][3]) and x[-1]==independent_tag(x)
        assert all(x[1:]==(rev,payload,rev,1) and attempts[x[0]-1][3]=="committed" for x in effects+releases)
        assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
        assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
    return dict(seed=seed,case=case,generation=g,statuses=list(actual[1]),effects=len(effects),releases=len(releases),receipts=len(rr))

def main(evaluator,gate):
    start=time.monotonic()
    with tempfile.TemporaryDirectory() as tmp:
        rows=[scenario(Path(tmp)/f"{seed}-{case}.db",seed,case,evaluator,gate) for seed in SEEDS for case in CASES]
    print(json.dumps(dict(backend="actual_compiled_rust",cases=len(rows),rows=rows,wall_s=time.monotonic()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),sort_keys=True),flush=True)
if __name__=="__main__":main(*sys.argv[1:])
