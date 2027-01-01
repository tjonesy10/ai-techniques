"""Frozen source/authority/receipt interleavings using actual compiled Rust."""
import hashlib,itertools,json,select,sqlite3,subprocess,sys,tempfile,time
from contextlib import closing
from pathlib import Path
from tools import claim_expression as ce, x645_claim_intent as intent
from tools.x642_split_release import BASE,observe
from runtime.verified.adapters import generation_effect_fixture as gen,workflow_generation_fixture as wf,split_generation_release_fixture as split,claim_source_fixture as source

from runtime.verified.adapters.bounded_claim_flow import Stage, direct, OK

MODES=("identical","unrelated","ambiguous","value_changed","operand_order","revoked","source_missing","crash_before","publisher_first","legacy_bypass")
SUCCESS={"identical","unrelated","crash_before","publisher_first"}

def scenario(folder,base,model,labels,mode,evaluator,gate,runner=direct,trace_sink=None):
    s,p,l=(folder/name for name in ("source.db","provider.db","local.db"))
    original,claim,_,_,_=intent.scenario(base,model,labels,"identical")
    request=source.request_for(original,claim)
    k=evidence=None
    def provision():
        nonlocal k
        k=wf.provision(p,evaluator,BASE,request,2,True,True)
        split.provision(l,p,k);source.provision(s,l,k,base,original,claim)
        return OK
    def admit():return OK if wf.admit(p,k,evaluator,BASE,request,2)=="admitted" else "hold"
    def reserve():return OK if gen.advance(p,k,0,gate)=="dispatch" else "hold"
    def commit():return OK if gen.endpoint(p,k,1)=="committed" else "hold"
    def read():
        nonlocal evidence
        evidence=observe(p,k,1)
        return OK
    question=original;generation=1;points=base
    replay=None;conflict=False;exits=0;out=None;ambiguous=None
    def settle():
        nonlocal question,generation,points,replay,conflict,exits,out,ambiguous
        if mode in ("unrelated","ambiguous","value_changed","operand_order"):
            _,_,question,points,_=intent.scenario(base,model,labels,mode)
            if mode!="operand_order":source.update(s,points);generation=2
        if mode=="revoked":
            with closing(gen.connect(p)) as db:db.execute("UPDATE authority SET read_ok=0")
        def pub():return source.publish(s,l,p,k,gate,evidence,original,claim,question,timeout=0.5)
        def child(crash):
            return subprocess.Popen([sys.executable,"-m","tools.x646_atomic_source_publication","--child",str(s),str(l),str(p),k,gate,original,ce.canonical(claim),crash],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
        conflict=False;exits=0;replay=None
        if mode=="source_missing":
            saved=s.with_suffix(".saved");s.rename(saved)
            try:out=pub();assert not s.exists()
            finally:saved.rename(s)
        elif mode=="legacy_bypass":out=split.publish(l,p,k,1,gate,evidence)
        elif mode=="crash_before":
            proc=child("before");o,e=proc.communicate(timeout=15);assert (proc.returncode,o,e)==(94,"","")
            exits=1
            with closing(gen.connect(l)) as db:assert db.execute("SELECT count(*) FROM published").fetchone()==(0,) and db.execute("SELECT count(*) FROM claim_source_receipt").fetchone()==(0,)
            out=pub();replay=pub()
        elif mode=="publisher_first":
            proc=child("race")
            try:
                assert select.select([proc.stdout],[],[],10)[0] and proc.stdout.readline().strip()=="locked"
                _,_,_,ambiguous,_=intent.scenario(base,model,labels,"ambiguous")
                try:source.update(s,ambiguous,timeout=0)
                except sqlite3.OperationalError as exc:
                    assert exc.sqlite_errorcode==sqlite3.SQLITE_BUSY;conflict=True
                assert conflict
                o,e=proc.communicate("continue\n",timeout=15)
                assert (proc.returncode,o.strip(),e)==(0,"first","")
                out=o.strip()
            finally:
                if proc.poll() is None:proc.kill();proc.communicate()
            source.update(s,ambiguous);replay=pub()
        else:
            out=pub()
            if mode in SUCCESS:replay=pub()
        return OK
    status,trace=runner({Stage.PROVISION:provision,Stage.ADMIT:admit,Stage.RESERVE:reserve,Stage.COMMIT:commit,Stage.OBSERVE:read,Stage.SETTLE:settle})
    assert status=="settled"
    if trace_sink is not None:trace_sink.append(trace)
    expected="first" if mode in SUCCESS else "hold" if mode=="revoked" else "hold_unavailable" if mode=="source_missing" else "hold_source"
    assert out==expected,(mode,out,expected)
    if mode in SUCCESS:assert replay==("hold_source" if mode=="publisher_first" else "replay")
    with closing(gen.connect(p)) as provider,closing(gen.connect(l)) as local,closing(gen.connect(s)) as src:
        payload,rev,g,released=provider.execute("SELECT payload,revision,generation,released FROM job").fetchone()
        assert (rev,g,released)==(1,1,0)
        assert provider.execute("SELECT request FROM contracts").fetchone()==(request,)
        assert provider.execute("SELECT generation,revision,payload,commit_revision,commit_write FROM effects").fetchall()==[(1,1,payload,1,1)]
        assert provider.execute("SELECT count(*) FROM releases").fetchone()==(0,)
        publications=local.execute("SELECT k,generation,revision,payload,tag,read_revision FROM published").fetchall()
        certificates=local.execute("SELECT k,intent,generation,source_digest FROM claim_source_receipt").fetchall()
        src_generation,src_points=src.execute("SELECT generation,points FROM source").fetchone()
        assert src_generation==(2 if mode=="publisher_first" else generation)
        assert json.loads(src_points)==(ambiguous if mode=="publisher_first" else points)
        published=mode in SUCCESS
        assert publications==([(k,1,1,payload,evidence[-1],1)] if published else [])
        assert certificates==([(k,ce.digest(dict(question=original,claim=claim)),generation,ce.digest(points))] if published else [])
        for db in (provider,local,src):
            assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
            assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
    return dict(model=model,labels=labels,mode=mode,out=out,replay=replay,publications=int(published),certificates=len(certificates),source_generation=src_generation,certificate_generation=generation if published else None,contention=conflict,actual_exit=exits)

def main(evaluator,gate):
    start=time.monotonic();path=Path("data/frontier_points.jsonl")
    assert hashlib.sha256(path.read_bytes()).hexdigest()==intent.PIN
    base=ce.load_points(path);assert len(base)==545
    rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for model,labels,mode in itertools.product(intent.FAMILIES,list(itertools.combinations(intent.LABELS,2)),MODES):
            folder=Path(tmp)/f"{model}-{labels[0]}-{labels[1]}-{mode}";folder.mkdir()
            rows.append(scenario(folder,base,model,labels,mode,evaluator,gate))
    assert len(rows)==60 and sum(r["publications"] for r in rows)==24 and sum(r["actual_exit"] for r in rows)==6 and sum(r["contention"] for r in rows)==6
    print(json.dumps(dict(backend="actual_compiled_rust",rows=rows,cases=len(rows),wall_s=time.monotonic()-start),sort_keys=True),flush=True)

if __name__=="__main__":
    if sys.argv[1]=="--child":
        _,_,s,l,p,k,gate,original,encoded,mode=sys.argv
        def barrier():
            print("locked",flush=True)
            assert input()=="continue"
        print(source.publish(s,l,p,k,gate,observe(p,k,1),original,json.loads(encoded),original,"before" if mode=="before" else "",locked=barrier if mode=="race" else None),flush=True)
    else:main(*sys.argv[1:])
