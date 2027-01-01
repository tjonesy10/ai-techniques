"""Frozen, explicit local interleavings, no external effects."""
import json, sqlite3, subprocess, sys, tempfile, time
from contextlib import closing
from pathlib import Path
from runtime.verified.adapters import generation_effect_fixture as gen
from runtime.verified.adapters import split_generation_release_fixture as split
from runtime.verified.adapters import workflow_generation_fixture as wf
from tools.x642_split_release import BASE, observe

CASES=("revoked_before","publisher_first","provider_locked","consumer_locked",
       "provider_missing","consumer_missing","provider_bad_schema","replay_revoked")
SEEDS=(643,644,645)
PUBLISHED={"publisher_first","replay_revoked"}
UNAVAILABLE={"provider_locked","consumer_locked","provider_missing","consumer_missing","provider_bad_schema"}

def scenario(folder,seed,case,evaluator,gate):
    provider=folder/"p.db"; local=folder/"l.db"
    request=f"run{seed} tenant1 supplier task7 1 fake-v1 deterministic-v1 fixture-v1 complete act 1 1 1 1 0 0\n".encode()
    k=wf.provision(provider,evaluator,BASE,request,2,True,True)
    split.provision(local,provider,k)
    assert wf.admit(provider,k,evaluator,BASE,request,2)=="admitted"
    assert gen.advance(provider,k,0,gate)=="dispatch"
    assert gen.endpoint(provider,k,1)=="committed"
    evidence=observe(provider,k,1)
    def pub():return split.publish(local,provider,k,1,gate,evidence,timeout=0.1)
    def revoke():
        with closing(gen.connect(provider)) as db:db.execute("UPDATE authority SET read_ok=0")
    blocked=False; stale_mutant=False
    if case=="revoked_before":
        # Snapshot was previously valid; a cached grant mutant would release.
        revoke();out=pub();stale_mutant=True
    elif case=="publisher_first":
        # The child signals only after acquiring its provider write lock.
        p=subprocess.Popen([sys.executable,"-m","tools.x643_authority_interleaving","--child",
                            str(local),str(provider),k,gate],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        try:
            import select
            assert select.select([p.stdout],[],[],10)[0] and p.stdout.readline().strip()=="locked"
            with closing(sqlite3.connect(provider,isolation_level=None,timeout=0)) as db:
                try:db.execute("UPDATE authority SET read_ok=0")
                except sqlite3.OperationalError as exc:
                    assert exc.sqlite_errorcode==sqlite3.SQLITE_BUSY
                    blocked=True
            assert blocked
            result,err=p.communicate("continue\n",timeout=10)
            assert p.returncode==0 and not err and result.strip()=="first",(result,err)
        finally:
            if p.poll() is None:p.kill();p.communicate()
        revoke();out=pub()
    elif case in ("provider_locked","consumer_locked"):
        target=provider if case=="provider_locked" else local
        with closing(gen.connect(target)) as db:
            db.execute("BEGIN IMMEDIATE");out=pub();db.execute("ROLLBACK")
    elif case in ("provider_missing","consumer_missing","provider_bad_schema"):
        target=local if case=="consumer_missing" else provider
        backup=target.with_suffix(".saved")
        target.rename(backup)
        if case=="provider_bad_schema":
            with closing(sqlite3.connect(target)) as db:db.execute("CREATE TABLE unrelated(x INTEGER)")
        try:
            out=pub()
            assert target.exists()==(case=="provider_bad_schema")
        finally:
            if target.exists():target.unlink()
            backup.rename(target)
    elif case=="replay_revoked":
        assert pub()=="first";revoke();out=pub();stale_mutant=True
    else:raise ValueError(case)
    assert out==("hold_unavailable" if case in UNAVAILABLE else "hold"),(case,out)
    with closing(gen.connect(provider)) as p, closing(gen.connect(local)) as l:
        job=p.execute("SELECT payload,revision,generation,released FROM job").fetchone()
        payload,rev,g,released=job
        assert (rev,g,released)==(1,1,0)
        assert p.execute("SELECT generation,revision,payload,commit_revision,commit_write FROM effects").fetchall()==[(1,1,payload,1,1)]
        assert p.execute("SELECT count(*) FROM releases").fetchone()==(0,)
        assert p.execute("SELECT revision,read_ok,write_ok FROM authority").fetchone()==(1,0 if case in PUBLISHED|{"revoked_before"} else 1,1)
        pubs=l.execute("SELECT k,generation,revision,payload,tag,read_revision FROM published").fetchall()
        assert pubs==([(k,1,1,payload,evidence[-1],1)] if case in PUBLISHED else [])
        for db in (p,l):
            assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
            assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
    return dict(seed=seed,case=case,out=out,publications=len(pubs),contention=blocked,stale_mutant=stale_mutant)

def main(evaluator,gate):
    t=time.monotonic();rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for seed in SEEDS:
            for case in CASES:
                folder=Path(tmp)/f"{seed}-{case}";folder.mkdir()
                rows.append(scenario(folder,seed,case,evaluator,gate))
    print(json.dumps(dict(backend="actual_compiled_rust",cases=len(rows),rows=rows,wall_s=time.monotonic()-t),sort_keys=True),flush=True)

if __name__=="__main__":
    if sys.argv[1]=="--child":
        _,_,local,provider,k,gate=sys.argv
        def barrier():
            print("locked",flush=True)
            assert input()=="continue"
        print(split.publish(local,provider,k,1,gate,observe(provider,k,1),locked=barrier),flush=True)
    else:main(*sys.argv[1:])
