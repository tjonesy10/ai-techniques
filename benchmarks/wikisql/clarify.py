"""Idealized slot clarification policies, using frozen X61 typed model."""
import bisect,copy,hashlib,json,pickle,platform,random,sys,time
from pathlib import Path
from . import model as base
import pyarrow.parquet as pq

EDGES=[0,.25,.5,1,1.5,2,3,4]
MODES=["random","raw","select","cal-fixed","cal-cascade"]
BUDGETS=[25,50]
EXPECTED="1ca10b8e8d24aa3abf13140a58f5255b697ca0a7d11fc25af4a9d397e4d77f62"
def filehash(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def query_predictions(xs,m):
    scores=m["agg"].decision_function([x["question"] for x in xs])
    out=[]
    for x,ag in zip(xs,scores):
        c,cm=base.argmax(m["where"].decision_function(x["cf"]))
        s,sm=base.argmax(m["select"].decision_function(base.selectfeatures(x,c)))
        a,am=base.argmax(ag)
        out.append({"idx":x["idx"],"base":[s,int(m["agg"].classes_[a]),c],"margins":[sm,am,cm]})
    return out
def correction(x,p,slot,m,cascade=False):
    q=p.copy();q[slot]=x["gold"][slot]
    if cascade and slot==2 and q[2]!=p[2]:
        q[0]=base.argmax(m["select"].decision_function(base.selectfeatures(x,q[2])))[0]
    return q
def bucket(row,slot):
    return str(int(row["base"][2]!=0))+":"+str(bisect.bisect_right(EDGES,row["margins"][slot]))
def calibrate(xs,preds,m):
    result={}
    for cascade in (False,True):
        entries=[]
        for slot in range(3):
            bins={};total=0
            for x,p in zip(xs,preds):
                b=bucket(p,slot);r=correction(x,p["base"],slot,m,cascade)
                delta=int(r==x["gold"])-int(p["base"]==x["gold"]);total+=delta
                stat=bins.setdefault(b,[0,0]);stat[0]+=1;stat[1]+=delta
            entries.append({"sum":total,"n":len(xs),"bins":bins})
        result["cascade" if cascade else "fixed"]=entries
    return result
def gain(cal,row,slot,cascade):
    r=cal["cascade" if cascade else "fixed"][slot];n,s=r["bins"].get(bucket(row,slot),[0,0])
    return (s+10*r["sum"]/r["n"])/(n+10)
def allocations(preds,cal):
    rng=random.Random(6201);order=[r["idx"] for r in preds];rng.shuffle(order)
    random_slots={i:rng.randrange(3) for i in order}
    rankings={"random":[[i,random_slots[i]] for i in order]}
    for mode in MODES[1:]:
        rows=[]
        for p in preds:
            margins=p["margins"]
            if mode=="raw":
                slot=min(range(3),key=lambda k:(margins[k],k));rank=margins[slot]
            elif mode=="select":slot=0;rank=margins[0]
            else:
                cas=mode=="cal-cascade"
                slot=max(range(3),key=lambda k:(gain(cal,p,k,cas),-k));rank=-gain(cal,p,slot,cas)
            rows.append((rank,p["idx"],slot))
        rankings[mode]=[[i,k] for _,i,k in sorted(rows)]
    return {f"{mode}/{b}":rankings[mode][:len(preds)*b//100] for b in BUDGETS for mode in MODES}
def read_new(path,limit=4000):
    old=set();xs=[];skipped=0;scanned=0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=512):
        for row in batch.to_pylist():
            i=scanned;scanned+=1;table=row["table"]["id"]
            if i<4262:old.add(table);continue
            if table in old:skipped+=1;continue
            try:x=base.parse(row)
            except (ValueError,TypeError,IndexError,OverflowError):continue
            x["idx"]=i;xs.append(x)
            if len(xs)==limit:return xs,dict(scanned=scanned,old_tables=len(old),overlap_excluded=skipped,eligible=len(xs),new_tables=len({x["table"] for x in xs}))
    return xs,dict(scanned=scanned,old_tables=len(old),overlap_excluded=skipped,eligible=len(xs),new_tables=len({x["table"] for x in xs}))
def runfit():
    ts=time.perf_counter()
    train,_,_=base.read("datafiles/train.parquet",9000);dev,_,_=base.read("datafiles/validation.parquet",1500)
    m,meta=base.fit(train,dev);blob=pickle.dumps(m,protocol=5)
    h=hashlib.sha256(blob).hexdigest();assert h==EXPECTED
    Path("model.pkl").write_bytes(blob)
    preds=query_predictions(dev,m);cal=calibrate(dev,preds,m)
    frozen={"model_sha":h,"model_bytes":len(blob),"train_sha":filehash("datafiles/train.parquet"),"dev_sha":filehash("datafiles/validation.parquet"),"fit_seconds":meta["fit_seconds"],"full_refit_calibration_seconds":time.perf_counter()-ts,"dev":len(dev),"calibration":cal}
    Path("frozen.json").write_text(json.dumps(frozen,indent=2,sort_keys=True)+"\n")
    print({k:v for k,v in frozen.items() if k!="calibration"})
def run(dest):
    f=json.loads(Path("frozen.json").read_text())
    assert filehash("model.pkl")==EXPECTED==f["model_sha"]
    m=pickle.loads(Path("model.pkl").read_bytes())
    ts=time.perf_counter();xs,meta=read_new("datafiles/test.parquet");prep=time.perf_counter()-ts
    ts=time.perf_counter();preds=query_predictions(xs,m);predictsec=time.perf_counter()-ts
    ts=time.perf_counter();plans=allocations(preds,f["calibration"]);plansec=time.perf_counter()-ts
    selections={k:dict(v) for k,v in plans.items()}
    ts=time.perf_counter();rows=[];summary={};single=0
    for x,p in zip(xs,preds):
        q=p["base"];g=x["gold"];goldhash=base.outcome(g,x);assert goldhash is not None
        # Only after allocation, calculate oracle interventions and score them.
        variants=[q]+[correction(x,q,k,m) for k in range(3)]+[correction(x,q,2,m,True)]
        hashes=[base.outcome(v,x) for v in variants]
        single+=sum(a!=b for a,b in zip(q,g))==1
        row={**p,"table_hash":base.sha(x["table"]),"gold":g,"gold_answer":goldhash,"cascade_select":variants[4][0],"answer_hashes":hashes}
        rows.append(row)
        for pol in ["unreviewed"]+list(selections):
            slot=selections.get(pol,{}).get(x["idx"],-1)
            k=0 if slot==-1 else 4 if slot==2 and pol.startswith("cal-cascade") else slot+1
            pred=variants[k];h=hashes[k];lf=pred==g;ex=h==goldhash and h is not None
            s=summary.setdefault(pol,{"total":0,"logical":0,"execution":0,"false_execution":0,"accepted":0,"asks":0,"slot_asks":[0,0,0],"gains":0,"regressions":0})
            s["total"]+=1;s["logical"]+=lf;s["execution"]+=ex;s["false_execution"]+=ex and not lf;s["accepted"]+=h is not None
            s["gains"]+=lf and q!=g;s["regressions"]+=not lf and q==g
            if slot>=0:s["asks"]+=1;s["slot_asks"][slot]+=1
    executionsec=time.perf_counter()-ts
    report={"frozen":f,"meta":meta,"test_sha":filehash("datafiles/test.parquet"),"summary":summary,"single_slot_errors":single,"plans":plans,"rows":rows,"timing":{"preparation_seconds":prep,"predict_seconds":predictsec,"allocation_seconds":plansec,"all_counterfactual_execution_seconds":executionsec},"python":sys.version,"platform":platform.platform()}
    Path(dest).write_text(json.dumps(report,separators=(",",":"))+"\n")
    print({k:v for k,v in report.items() if k not in {"rows","plans","frozen"}})
if __name__=="__main__":
    if sys.argv[1]=="fit":runfit()
    else:run(sys.argv[1])
