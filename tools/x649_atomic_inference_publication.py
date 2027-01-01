"""Materialized historical receipt interleavings with actual compiled Rust."""
import itertools,json,select,sqlite3,subprocess,sys,tempfile,time
from contextlib import closing
from pathlib import Path
from tools import claim_expression as ce,x645_claim_intent as intent,x648_inference_receipt_binding as history
from tools.x642_split_release import BASE,observe
from runtime.verified.adapters import generation_effect_fixture as gen,workflow_generation_fixture as wf,split_generation_release_fixture as split,claim_source_fixture as source,claim_inference_fixture as inf

MODES=("intact","absent","compensation","native_hash","backend")
EXTRA=("unrelated","revoked","source_bypass","direct_bypass","crash_before","crash_after","publisher_first")
GOOD=set(("intact","unrelated","crash_before","crash_after","publisher_first"))

def materials():
    pins=json.loads(history.PINS.read_text())
    files={n:(history.SOURCE/n).read_bytes() for n in pins["files"]}
    return pins,files

def changed(files,model,mode):
    out=dict(files);name=f"{model}-result.json"
    if mode=="absent":del out[name]
    else:
        v=json.loads(out[name]);history.mutate_result(v,mode)
        out[name]=ce.canonical(v).encode()
    return out

def scenario(folder,base,model,labels,arm,mode,evaluator,gate,pins,files):
    s,p,l=(folder/name for name in ("source.db","provider.db","local.db"))
    original,claim,_,_,_=intent.scenario(base,model,labels,"identical")
    request=source.request_for(original,claim)
    k=wf.provision(p,evaluator,BASE,request,2,True,True)
    split.provision(l,p,k);inf.provision(s,l,k,base,original,claim,files,pins,arm=="bound")
    identity=inf.digest(claim,base,files,pins)
    assert wf.admit(p,k,evaluator,BASE,request,2)=="admitted"
    assert gen.advance(p,k,0,gate)=="dispatch" and gen.endpoint(p,k,1)=="committed"
    evidence=observe(p,k,1)
    points=base;generation=1;exits=0;conflict=False;replay=None
    def pub():return inf.publish(s,l,p,k,gate,evidence,original,claim,original,pins,timeout=.5)
    def legacy():return source.publish(s,l,p,k,gate,evidence,original,claim,original,timeout=.5)
    def child(crash):
        return subprocess.Popen([sys.executable,"-m","tools.x649_atomic_inference_publication","--child",str(s),str(l),str(p),k,gate,original,ce.canonical(claim),crash],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)
    if mode in MODES[1:]:
        inf.update(s,changed(files,model,mode));generation=2
    if arm=="legacy":out=legacy()
    elif mode=="source_bypass":out=legacy()
    elif mode=="direct_bypass":out=split.publish(l,p,k,1,gate,evidence)
    elif mode=="revoked":
        with closing(gen.connect(p)) as db:db.execute("UPDATE authority SET read_ok=0")
        out=pub()
    elif mode=="unrelated":
        _,_,_,points,_=intent.scenario(base,model,labels,"unrelated")
        source.update(s,points);generation=2;out=pub()
    elif mode in ("crash_before","crash_after"):
        before=mode=="crash_before";proc=child("before" if before else "after")
        o,e=proc.communicate(timeout=15);assert (proc.returncode,o,e)==(94 if before else 95,"","")
        exits=1
        with closing(gen.connect(l)) as db:
            for table in ("published","claim_source_receipt","claim_inference_receipt"):
                assert db.execute(f"SELECT count(*) FROM {table}").fetchone()==(int(not before),)
        out=pub();replay=pub()
        assert out==("first" if before else "replay") and replay=="replay"
    elif mode=="publisher_first":
        proc=child("race")
        try:
            assert select.select([proc.stdout],[],[],10)[0] and proc.stdout.readline().strip()=="locked"
            damaged=changed(files,model,"native_hash")
            try:inf.update(s,damaged,timeout=0)
            except sqlite3.OperationalError as e:
                assert e.sqlite_errorcode==sqlite3.SQLITE_BUSY;conflict=True
            assert conflict
            o,e=proc.communicate("continue\n",timeout=15);assert (proc.returncode,o.strip(),e)==(0,"first","")
            out=o.strip()
        finally:
            if proc.poll() is None:proc.kill();proc.communicate()
        inf.update(s,damaged);replay=pub();assert replay=="hold_inference"
    else:out=pub()
    expected="first" if arm=="legacy" or mode in GOOD else "hold" if mode=="revoked" else "hold_source" if mode=="direct_bypass" else "hold_inference"
    if mode=="crash_after":expected="replay"
    assert out==expected,(mode,out,expected)
    success=arm=="legacy" or mode in GOOD
    with closing(gen.connect(l)) as db,closing(gen.connect(p)) as provider,closing(gen.connect(s)) as src:
        assert db.execute("SELECT count(*) FROM published").fetchone()==(int(success),)
        assert db.execute("SELECT k,intent,generation,source_digest FROM claim_source_receipt").fetchall()==([(k,source.intent_digest(original,claim),generation,ce.digest(points))] if success else [])
        if arm=="bound":
            assert db.execute("SELECT k,receipt_digest FROM claim_inference_receipt").fetchall()==([(k,identity)] if success else [])
        assert provider.execute("SELECT count(*) FROM releases").fetchone()==(0,)
        assert src.execute("SELECT generation FROM source").fetchone()==(2 if mode=="publisher_first" else generation,)
        for conn in (db,provider,src):
            assert conn.execute("PRAGMA integrity_check").fetchone()==("ok",)
            assert conn.execute("PRAGMA foreign_key_check").fetchall()==[]
    return dict(model=model,labels=labels,arm=arm,mode=mode,out=out,replay=replay,published=success,certificate=identity if success and arm=="bound" else None,exits=exits,contention=conflict)

def main(evaluator,gate):
    start=time.monotonic();pins,files=materials()
    path=Path("data/frontier_points.jsonl");assert history.sha(path.read_bytes())==intent.PIN
    base=ce.load_points(path);rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for model,labels in itertools.product(intent.FAMILIES,itertools.combinations(intent.LABELS,2)):
            for arm,modes in (("legacy",MODES),("bound",MODES+EXTRA)):
                for mode in modes:
                    folder=Path(tmp)/f"{model}-{labels[0]}-{labels[1]}-{arm}-{mode}";folder.mkdir()
                    rows.append(scenario(folder,base,model,labels,arm,mode,evaluator,gate,pins,files))
    legacy=[r for r in rows if r["arm"]=="legacy"];bound=[r for r in rows if r["arm"]=="bound"]
    assert len(rows)==102 and sum(r["published"] for r in legacy)==30 and sum(r["published"] for r in bound)==30
    assert sum(r["exits"] for r in bound)==12 and sum(r["contention"] for r in bound)==6
    print(json.dumps(dict(backend="actual_compiled_rust",rows=rows,cases=len(rows),wall_s=time.monotonic()-start),sort_keys=True),flush=True)

if __name__=="__main__":
    if sys.argv[1]=="--child":
        _,_,s,l,p,k,gate,original,encoded,mode=sys.argv
        def barrier():
            print("locked",flush=True);assert input()=="continue"
        pins,_=materials()
        print(inf.publish(s,l,p,k,gate,observe(p,k,1),original,json.loads(encoded),original,pins,mode if mode!="race" else "",locked=barrier if mode=="race" else None),flush=True)
    else:main(*sys.argv[1:])
