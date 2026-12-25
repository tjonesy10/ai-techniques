import json,pickle,sys,time,hashlib,platform
from pathlib import Path
from .model import *

def filehash(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def runfit():
    t=time.perf_counter();train,tm,ti=read("datafiles/train.parquet",9000);dev,dm,di=read("datafiles/validation.parquet",1500)
    assert not ti&di
    preparation=time.perf_counter()-t
    m,meta=fit(train,dev)
    b=pickle.dumps(m,protocol=5);Path("model.pkl").write_bytes(b)
    meta.update({"train":tm,"dev":dm,"preparation_seconds":preparation,"model_bytes":len(b),"model_sha":hashlib.sha256(b).hexdigest(),"train_sha":filehash("datafiles/train.parquet"),"dev_sha":filehash("datafiles/validation.parquet")})
    Path("frozen.json").write_text(json.dumps(meta,indent=2)+"\n");print(meta)

def runtest(dest):
    frozen=json.loads(Path("frozen.json").read_text());assert filehash("model.pkl")==frozen["model_sha"]
    m=pickle.loads(Path("model.pkl").read_bytes())
    t=time.perf_counter();xs,meta,ids=read("datafiles/test.parquet",4000)
    # Ensure table disjointness against all source train/dev, not only sampled rows.
    for name in ("train","validation"):
        other=set()
        for b in pq.ParquetFile("datafiles/"+name+".parquet").iter_batches(batch_size=512,columns=["table.id"]):
            other.update(r["table"]["id"] for r in b.to_pylist())
        assert not ids&other
    prep=time.perf_counter()-t
    ts=time.perf_counter();rule=[predict_rule(x) for x in xs];rule_seconds=time.perf_counter()-ts
    ts=time.perf_counter();scores=m["agg"].decision_function([x["question"] for x in xs])
    learned=[predict_learned(x,m,a) for x,a in zip(xs,scores)];learned_seconds=time.perf_counter()-ts
    ts=time.perf_counter();ablation=[[rulesel(x,p[2]),p[1],p[2]] for x,(p,z) in zip(xs,learned)];ablation_extra=time.perf_counter()-ts
    ts=time.perf_counter();rows=[];summary={}
    for i,x in enumerate(xs):
        gold=x["gold"];ans=outcome(gold,x);assert ans is not None
        p,z=learned[i]
        candidates={"rule":rule[i],"learned":p,"rule-select":ablation[i],"gate":p if m["gate"] is not None and z>=m["gate"] else None}
        receipts={}
        for policy,v in candidates.items():
            result=outcome(v,x) if v is not None else None
            receipts[policy]={"query":v,"answer_hash":result}
            name=policy+"/"+("none" if gold[2]==0 else "one")
            s=summary.setdefault(name,{"total":0,"accepted":0,"logical":0,"execution":0,"false_execution":0,"selection":0,"aggregation":0,"condition":0})
            s["total"]+=1;s["accepted"]+=result is not None
            lf=v==gold;ex=result==ans and result is not None
            s["logical"]+=lf;s["execution"]+=ex;s["false_execution"]+=ex and not lf
            if v is not None:
                for k,field in enumerate(("selection","aggregation","condition")):s[field]+=v[k]==gold[k]
        rows.append({"idx":x["idx"],"table_hash":sha(x["table"]),"gold":gold,"gold_answer":ans,"margin":z,"receipts":receipts})
    total=time.perf_counter()-ts
    report={"frozen":frozen,"meta":meta,"test_sha":filehash("datafiles/test.parquet"),"summary":summary,"rows":rows,"timing":{"test_preparation_seconds":prep,"lexical_seconds":rule_seconds,"learned_seconds":learned_seconds,"ablation_extra_seconds":ablation_extra,"all_execution_and_metrics_seconds":total},"python":sys.version,"platform":platform.platform()}
    Path(dest).write_text(json.dumps(report,separators=(",",":"))+"\n");print({k:v for k,v in report.items() if k!="rows"})
if __name__=="__main__":
    if sys.argv[1]=="fit":runfit()
    else:runtest(sys.argv[1])
