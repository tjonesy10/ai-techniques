"""Fine-grained unknown intent test with same-model centroid gate."""
import argparse, base64, csv, json, random, sys, time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from benchmarks.clinc.evaluate import create, sha
import joblib
import numpy as np
from scipy.sparse import csr_matrix
from sklearn.preprocessing import normalize
import sklearn

HASHES={"train.csv":"b06e26ac675513959a63135f11b94ea7786ed02da65db93a5650d8838cbc664b","test.csv":"d12d6e3bc4c3103966ae786dc435913c0c563dfa328f5a3646d0e62cfeeb474d","categories.json":"53261da888122daf2d120d925458631d9619e15d82e56052e7a42e535ce32b63"}
SCORE=[-1e9]+[i/100 for i in range(-100,151,5)]+[1e9]
SIM=[-1]+[i/20 for i in range(21)]+[2]
POLICIES=("always","score","centroid","combined")
def now():return datetime.now(timezone.utc).isoformat()
def load(path,stage):
    for n in HASHES:
        if sha(path/n)!=HASHES[n]:raise ValueError("source hash mismatch "+n)
    labels=sorted(json.loads((path/"categories.json").read_text()))
    with (path/"train.csv").open(newline="") as f:train=[(r["text"],r["category"]) for r in csv.DictReader(f)]
    assert len(labels)==77 and len(set(labels))==77 and len(train)==10003 and set(labels)=={l for _,l in train}
    if stage=="calibrate":return labels,train,None
    with (path/"test.csv").open(newline="") as f:test=[(r["text"],r["category"]) for r in csv.DictReader(f)]
    assert len(test)==3080 and set(labels)=={l for _,l in test}
    return labels,train,test

def groups(labels):
    shuffled=list(labels);random.Random(42).shuffle(shuffled)
    return [set(shuffled[i::5]) for i in range(5)]

def split(train,known,proxy):
    fit=[];val=[]
    for label in sorted(known):
        rows=[r for r in train if r[1]==label]
        random.Random(42).shuffle(rows)
        n=max(1,len(rows)//5)
        val+=rows[:n];fit+=rows[n:]
    return fit,val+[r for r in train if r[1] in proxy],len(val)

def fit_model(rows):
    m=create("word")
    t=time.perf_counter();m.fit([x for x,_ in rows],[l for _,l in rows]);s=time.perf_counter()-t
    t=time.perf_counter();x=m.named_steps["features"].transform([x for x,_ in rows])
    labels=np.array([l for _,l in rows])
    center=normalize(csr_matrix(np.vstack([np.asarray(x[labels==label].mean(axis=0)).ravel() for label in m.classes_])))
    return m,center,s,time.perf_counter()-t

def predictions(m,center,rows):
    t=time.perf_counter();x=m.named_steps["features"].transform([x for x,_ in rows])
    s=m.named_steps["svm"].decision_function(x);idx=np.argmax(s,axis=1)
    scores=s[np.arange(len(rows)),idx];pred=m.classes_[idx]
    score_time=time.perf_counter()-t
    t=time.perf_counter();sim=np.asarray(x.multiply(center[idx]).sum(axis=1)).ravel()
    return pred,np.array([l for _,l in rows]),scores,sim,score_time,time.perf_counter()-t

def counts(pred,gold,accepted,n):
    a=accepted[:n];correct=pred[:n]==gold[:n]
    return {"known_n":n,"known_accepted":int(a.sum()),"known_correct":int((a&correct).sum()),"unknown_n":len(gold)-n,"unknown_rejected":int((~accepted[n:]).sum())}

def select(pred,gold,score,sim,n,policy):
    sg=SCORE if policy in ("score","combined") else [-1e9]
    cg=SIM if policy in ("centroid","combined") else [-1]
    best=None
    for a in sg:
        for b in cg:
            c=counts(pred,gold,(score>=a)&(sim>=b),n)
            accepted=c["known_accepted"]
            if not accepted or 100*c["known_correct"]<95*accepted or 10*c["unknown_rejected"]<9*c["unknown_n"]:continue
            key=(accepted,c["known_correct"],c["unknown_rejected"],a,b)
            if best is None or key>best[0]:best=(key,a,b,c)
    if best:return {"score":best[1],"sim":best[2],"validation":best[3]}
    a,b=(1e9,-1) if policy=="score" else (-1e9,2)
    return {"score":a,"sim":b,"validation":counts(pred,gold,(score>=a)&(sim>=b),n)}

def calibrate(labels,train,cal):
    cal.mkdir(parents=True,exist_ok=False);gg=groups(labels)
    report={"started_at":now(),"dataset_sha256":HASHES,"sklearn":sklearn.__version__,"folds":[]}
    started=time.monotonic()
    for i,target in enumerate(gg):
        proxy=gg[(i+1)%5];known=set(labels)-target-proxy
        fit,val,n=split(train,known,proxy)
        assert {l for _,l in fit}==known and {l for _,l in val}==known|proxy
        m,center,seconds,cs=fit_model(fit);p=cal/f"{i}.joblib";joblib.dump((m,center),p,compress=3)
        pred,gold,score,sim,st,ct=predictions(m,center,val)
        gates={policy:select(pred,gold,score,sim,n,policy) for policy in POLICIES[1:]}
        report["folds"].append({"i":i,"target":sorted(target),"proxy":sorted(proxy),"fit_n":len(fit),"validation_known":n,"validation_proxy":len(val)-n,"model_sha256":sha(p),"bytes":p.stat().st_size,"fit_seconds":seconds,"centroid_fit_seconds":cs,"score_seconds":st,"centroid_seconds":ct,"gates":gates})
        print(i, {k:(v["score"],v["sim"],v["validation"]["known_accepted"]) for k,v in gates.items()},flush=True)
        if time.monotonic()-started>300:raise TimeoutError("calibration budget")
    report["completed_at"]=now();(cal/"calibration.json").write_text(json.dumps(report,indent=2)+"\n")

def test(labels,train,rows,cal,out):
    frozen=json.loads((cal/"calibration.json").read_text());out.mkdir(parents=True,exist_ok=False)
    gg=groups(labels);ids={l:i for i,l in enumerate(labels)}
    report={"started_at":now(),"calibration_sha256":sha(cal/"calibration.json"),"folds":[],"wall_power_w":None,"total_energy_j":None}
    for i,target in enumerate(gg):
        proxy=gg[(i+1)%5];known=set(labels)-target-proxy
        f=frozen["folds"][i];p=cal/f"{i}.joblib"
        assert sha(p)==f["model_sha256"] and set(f["target"])==target and set(f["proxy"])==proxy
        m,center=joblib.load(p) # locally generated
        known_rows=[r for r in rows if r[1] in known];target_rows=[r for r in rows if r[1] in target]
        data=known_rows+target_rows;n=len(known_rows)
        pred,gold,score,sim,st,ct=predictions(m,center,data)
        masks={"always":np.ones(len(data),dtype=bool)}
        for name,g in f["gates"].items():masks[name]=(score>=g["score"])&(sim>=g["sim"])
        raw=bytes(v for j,label in enumerate(pred) for v in (ids[label],sum(int(masks[k][j])*(1<<b) for b,k in enumerate(POLICIES[1:]))))
        (out/f"predictions-{i}.b64").write_text(base64.b64encode(raw).decode()+"\n")
        fit,_,_=split(train,known,proxy);texts={x.casefold().strip() for x,_ in fit}
        report["folds"].append({"i":i,"target":sorted(target),"proxy":sorted(proxy),"normalized_fit_overlap":sum(x.casefold().strip() in texts for x,_ in data),"score_seconds":st,"centroid_seconds":ct,"metrics":{k:counts(pred,gold,v,n) for k,v in masks.items()}})
    report["totals"]={p:{k:sum(f["metrics"][p][k] for f in report["folds"]) for k in report["folds"][0]["metrics"][p]} for p in POLICIES}
    report["completed_at"]=now();(out/"report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report["totals"],indent=2))

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("stage",choices=["calibrate","test"])
    for name in ("data","cal"):ap.add_argument("--"+name,type=Path,required=True)
    ap.add_argument("--out",type=Path);a=ap.parse_args()
    labels,train,rows=load(a.data,a.stage)
    if a.stage=="calibrate":calibrate(labels,train,a.cal)
    else:test(labels,train,rows,a.cal,a.out)
