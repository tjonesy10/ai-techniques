"""Source-bound real lab claim calculation, local durable release simulation."""
import hashlib,itertools,json,sys,tempfile,time
from contextlib import closing
from pathlib import Path
from tools import claim_expression as ce, x162_audit as audit
from tools.x642_split_release import BASE, observe, child, finish
from runtime.verified.adapters import generation_effect_fixture as gen
from runtime.verified.adapters import workflow_generation_fixture as wf
from runtime.verified.adapters import split_generation_release_fixture as split

PIN="e73dd7e19112b73b8978b65832821688ca028bd019855cc08694e137f21a60f3"
SNAPSHOT_PIN="ea5a95710db242340f75f8cdd5d43401ca8c3ce3cab231ed11b9bbfe9474ddab"
MODES=("valid","wrong_value","stale_digest","revoked","crash_recovery")
MODELS=("dory1","inkling3")
LABELS=("current","none","refresh")

def scenario(folder,points,model,labels,mode,evaluator,gate):
    a,b=(points[f"FP-X372-{model}-{label}"] for label in labels)
    c=dict(op="delta",axis="cost",a=a["id"],b=b["id"],a_digest=ce.digest(a),b_digest=ce.digest(b),
           scope_digest=ce.digest(ce.scope(a)),unit=a["cost_unit"],expected=a["cost_value"]-b["cost_value"])
    if mode=="wrong_value":c["expected"]+=1
    if mode=="stale_digest":c["a_digest"]="0"*64
    result=ce.compile_claim(c,points)
    expected_valid=mode not in ("wrong_value","stale_digest")
    expected_status={"wrong_value":"VALUE_MISMATCH","stale_digest":"STALE"}.get(mode,"VALID")
    assert result["status"]==expected_status
    # independent Decimal arithmetic, source identity, scope and rendered statement
    audit.verify(dict(id=mode,claim=c,expected_valid=expected_valid),
                 dict(id=mode,compiled=result,numeric=ce.numeric_only(c,points)),points)
    # The exact candidate and checked result are part of the durable contract.
    # This is not a general-purpose language-to-intent or trusted remote verifier.
    material=dict(source_sha256=PIN,snapshot_sha256=SNAPSHOT_PIN,claim=c,checked=result,mode=mode)
    run="claim"+ce.digest(material)
    request=f"{run} tenant1 supplier task7 1 fake-v1 deterministic-v1 fixture-v1 complete act {int(expected_valid)} 1 1 1 0 0\n".encode()
    provider=folder/"p.db";local=folder/"l.db"
    k=wf.provision(provider,evaluator,BASE,request,2,True,True)
    split.provision(local,provider,k)
    decision=wf.admit(provider,k,evaluator,BASE,request,2)
    if not expected_valid:
        assert decision=="not_eligible"
        assert gen.advance(provider,k,0,gate)=="hold_admission"
        out=split.publish(local,provider,k,0,gate,None)
        assert out=="hold"
    else:
        assert decision=="admitted"
        assert gen.advance(provider,k,0,gate)=="dispatch"
        assert gen.endpoint(provider,k,1)=="committed"
        evidence=observe(provider,k,1)
        if mode=="revoked":
            with closing(gen.connect(provider)) as db:db.execute("UPDATE authority SET read_ok=0")
            out=split.publish(local,provider,k,1,gate,evidence)
            assert out=="hold"
        elif mode=="crash_recovery":
            assert finish(child(local,provider,k,1,gate,"before"),94)==""
            out=split.publish(local,provider,k,1,gate,evidence)
            assert out=="first"
            assert split.publish(local,provider,k,1,gate,evidence)=="replay"
        else:
            out=split.publish(local,provider,k,1,gate,evidence);assert out=="first"
    released=mode in ("valid","crash_recovery")
    with closing(gen.connect(provider)) as p,closing(gen.connect(local)) as l:
        payload,rev,g,local_release=p.execute("SELECT payload,revision,generation,released FROM job").fetchone()
        assert (rev,g,local_release)==(1,int(expected_valid),0)
        assert p.execute("SELECT request FROM contracts").fetchone()==(request,)
        assert p.execute("SELECT count(*) FROM effects").fetchone()==(int(expected_valid),)
        assert p.execute("SELECT count(*) FROM releases").fetchone()==(0,)
        rows=l.execute("SELECT k,generation,revision,payload,tag,read_revision FROM published").fetchall()
        assert rows==([(k,1,1,payload,observe(provider,k,1)[-1],1)] if released else [])
        for db in (p,l):
            assert db.execute("PRAGMA integrity_check").fetchone()==("ok",)
            assert db.execute("PRAGMA foreign_key_check").fetchall()==[]
    # Public lab output is produced only for an admitted, materialized receipt.
    return dict(model=model,labels=list(labels),mode=mode,status=result["status"],admission=decision,
                settlement=out,contract_material_hash=ce.digest(material),contract_payload=payload,
                published=result if released else None,effects=int(expected_valid))

def main(evaluator,gate):
    started=time.monotonic();source=Path("runtime/verified/fixtures/x644-frontier.jsonl")
    assert hashlib.sha256(source.read_bytes()).hexdigest()==SNAPSHOT_PIN
    points=ce.load_points(source);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for model in MODELS:
            for labels in itertools.combinations(LABELS,2):
                for mode in MODES:
                    folder=Path(tmp)/f"{model}-{labels[0]}-{labels[1]}-{mode}";folder.mkdir()
                    rows.append(scenario(folder,points,model,labels,mode,evaluator,gate))
    print(json.dumps(dict(backend="actual_compiled_rust",cases=len(rows),rows=rows,wall_s=time.monotonic()-started),sort_keys=True),flush=True)
if __name__=="__main__":main(*sys.argv[1:])
