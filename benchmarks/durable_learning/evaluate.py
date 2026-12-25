import argparse,gzip,hashlib,json,os,subprocess,sys,tempfile,time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
import numpy as np
from src.durable_learning import initialize,read,apply,restore
from src.reversible_nb import ReversibleNB
from src.sparse_nb import SparseNB,vectorizer

def now():return datetime.now(timezone.utc).isoformat()
def digest(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def fixture(n):
    texts=[f"red apple {n}","red apple","blue ocean","blue ocean","green field","green"]
    labels=["a","a","b","b","a","b"]
    target=n%3
    new=(("b" if labels[target]=="a" else "a") if n<3 else None)
    return texts,labels,[f"op-{n}","scope",str(target),0,new]

def reference(path,texts,labels,accepted):
    active=dict(enumerate(zip(texts,labels)))
    for _,_,target,_,label in accepted:
        i=int(target)
        if label is None:del active[i]
        else:active[i]=(texts[i],label)
    ref=SparseNB();ref.update([x for x,l in active.values()],[l for x,l in active.values()])
    m=read(path)
    assert m.model.labels==ref.labels
    assert np.array_equal(m.model.counts.toarray(),ref.counts.toarray())
    assert np.array_equal(m.model.docs,ref.docs)
    x=vectorizer().transform(["red apple","blue ocean","green","unseen"])
    assert np.array_equal(m.model.score(x),ref.score(x))
    for i,(text,label) in active.items():assert m.observations[str(i)][0]==label
    for i in set(range(len(texts)))-set(active):assert m.observations[str(i)][0] is None
    return m

def worker(path,req,method,crash,barrier=None,token=None):
    if barrier:
        Path(str(barrier)+"."+token).touch()
        deadline=time.monotonic()+15
        while not Path(barrier).exists():
            if time.monotonic()>deadline:raise TimeoutError("barrier")
            time.sleep(.005)
    try:print(apply(path,req,method,crash),flush=True)
    except ValueError as exc:print("rejected:"+str(exc),flush=True)

def command(path,req,method,crash,barrier=None,token=None):
    return [sys.executable,__file__,"--worker",json.dumps([str(path),req,method,crash,barrier,token])]

def rejected(path,req):
    before=read(path).checkpoint()
    try:apply(path,req)
    except ValueError:pass
    else:raise AssertionError(req)
    assert read(path).checkpoint()==before

def evaluate(out):
    start=now();tic=time.perf_counter();rows=[];races=[];validation=[]
    with tempfile.TemporaryDirectory() as tmp:
        for n in range(6):
            texts,labels,req=fixture(n)
            for mode in ("atomic","split"):
                for boundary in ("before_write","after_write","after_commit"):
                    db=Path(tmp)/f"{n}-{mode}-{boundary}.sqlite"
                    initial=ReversibleNB(texts,labels,"scope");initialize(db,initial)
                    result=subprocess.run(command(db,req,mode,boundary),capture_output=True,text=True,timeout=20)
                    assert result.returncode==73,(result.returncode,result.stderr)
                    try:status=apply(db,req,mode)
                    except ValueError as exc:status="rejected:"+str(exc)
                    m=reference(db,texts,labels,[req]);ack=m.receipts.get(req[0])==req[1:]
                    assert ack==(status in ("applied","retry"))
                    if mode=="atomic":
                        assert ack
                        before=m.checkpoint()
                        assert apply(db,req)=="retry" and read(db).checkpoint()==before
                        collision=list(req);collision[-1]="a" if req[-1]!="a" else "b"
                        rejected(db,collision)
                        rejected(db,["stale","scope",req[2],0,"a"])
                        rejected(db,["wrong-scope","other",req[2],1,"a"])
                    rows.append({"fixture":n,"mode":mode,"boundary":boundary,
                                 "exit_code":result.returncode,"retry":status,"receipt":ack,
                                 "exact_model":True,"snapshot_bytes":len(m.checkpoint())})
        for n in range(4):
            texts,labels,req=fixture(n);db=Path(tmp)/f"race-{n}.sqlite"
            initialize(db,ReversibleNB(texts,labels,"scope"))
            same=n<2;target=req[2] if same else str((int(req[2])+1)%3)
            other=["other","scope",target,0,("a" if labels[int(target)]=="b" else "b")]
            requests=[req,other];barrier=str(Path(tmp)/f"go-{n}")
            procs=[subprocess.Popen(command(db,r,"atomic",None,barrier,str(i)),stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True) for i,r in enumerate(requests)]
            deadline=time.monotonic()+15
            while not all(Path(barrier+"."+str(i)).exists() for i in range(2)):
                if time.monotonic()>deadline:raise TimeoutError("ready")
                time.sleep(.005)
            Path(barrier).touch()
            results=[]
            for proc in procs:
                stdout,stderr=proc.communicate(timeout=20)
                assert proc.returncode==0,stderr
                results.append(stdout.strip())
            accepted=[r for r,s in zip(requests,results) if s=="applied"]
            m=reference(db,texts,labels,accepted)
            assert len(accepted)==(1 if same else 2)
            assert all(m.receipts.get(r[0])==r[1:] for r in accepted)
            assert set(m.receipts)=={r[0] for r in accepted}
            assert all(s=="applied" or s=="rejected:inactive or stale revision" for s in results)
            races.append({"fixture":n,"same_target":same,"outcomes":results,"exact_model":True})
        m=ReversibleNB(*fixture(0)[:2],"scope")
        assert restore(m.checkpoint()).checkpoint()==m.checkpoint()
        for kind in ("count","index","docs"):
            d=json.loads(gzip.decompress(m.checkpoint()))
            if kind=="count":d["model"]["counts"][0]+=1
            elif kind=="index":d["observations"]["0"][2][0]=32768
            else:d["model"]["docs"][0]+=1
            try:restore(gzip.compress(json.dumps(d).encode()))
            except ValueError:validation.append(kind)
            else:raise AssertionError(kind)
    report={"started_at":start,"completed_at":now(),"elapsed_seconds":time.perf_counter()-tic,
            "crash_cases":rows,"races":races,"invalid_snapshots_rejected":validation,
            "implementation_sha256":digest("src/durable_learning.py"),"evaluator_sha256":digest(__file__),
            "wall_power_w":None}
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({"crashes":len(rows),"atomic_receipts":sum(r["receipt"] for r in rows if r["mode"]=="atomic"),
                     "split_receipts":sum(r["receipt"] for r in rows if r["mode"]=="split"),"races":races,
                     "invalid_snapshots_rejected":validation,"seconds":report["elapsed_seconds"]}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out");p.add_argument("--worker");a=p.parse_args()
    if a.worker:worker(*json.loads(a.worker))
    else:evaluate(a.out)
