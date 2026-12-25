"""Externally authored CLINC150 full split. Calibrate then freeze before test.
Requires NumPy, SciPy, scikit-learn, joblib; no LLM or remote inference.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import platform
import time

import joblib
import numpy as np
import scipy
import sklearn
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import Pipeline,FeatureUnion
from sklearn.svm import LinearSVC

DATA_SHA="36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0"
MODES=("word","wordchar")
SIZES={"train":15000,"val":3000,"oos_val":100,"test":4500,"oos_test":1000,"oos_train":100}
def sha(path):
    with path.open("rb") as f:return hashlib.file_digest(f,"sha256").hexdigest()

def dataset(path):
    if sha(path)!=DATA_SHA:raise ValueError("dataset checksum mismatch")
    data=json.loads(path.read_text())
    if {k:len(v) for k,v in data.items()}!=SIZES:raise ValueError("split size mismatch")
    return data

def create(mode):
    word=TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=25000,sublinear_tf=True,dtype=np.float64)
    features=word
    if mode=="wordchar":
        char=TfidfVectorizer(analyzer="char_wb",ngram_range=(3,5),min_df=2,max_features=35000,sublinear_tf=True,dtype=np.float64)
        features=FeatureUnion([("word",word),("char",char)])
    return Pipeline([("features",features),("svm",LinearSVC(C=1,dual="auto",random_state=42,max_iter=4000))])

def predict(model,rows):
    text=[row[0] for row in rows]
    gold=np.array([row[1] for row in rows])
    t=time.perf_counter()
    scores=model.decision_function(text)
    elapsed=time.perf_counter()-t
    top=np.argmax(scores,axis=1)
    labels=model.classes_[top]
    maximum=scores[np.arange(len(rows)),top]
    second=np.partition(scores,-2,axis=1)[:,-2]
    return labels,gold,maximum,maximum-second,elapsed

def metrics(pred,gold,accepted):
    known=gold!="oos"
    correct=accepted&known&(pred==gold)
    wrong=accepted&known&(pred!=gold)
    oos=~known
    n=int(known.sum());oos_n=int(oos.sum());a=int((accepted&known).sum())
    return {"known_n":n,"oos_n":oos_n,"known_accepted":a,"known_correct":int(correct.sum()),
            "known_wrong":int(wrong.sum()),"known_rejected":int((~accepted&known).sum()),
            "oos_accepted":int((accepted&oos).sum()),"oos_rejected":int((~accepted&oos).sum()),
            "known_coverage":a/n if n else None,"known_selective_accuracy":int(correct.sum())/a if a else None,
            "known_accuracy_including_rejections":int(correct.sum())/n if n else None,
            "oos_recall":int((~accepted&oos).sum())/oos_n if oos_n else None}

def gate(maximum,gap,threshold):
    if threshold is None:return np.ones(len(maximum),dtype=bool)
    return (maximum>=threshold["score"])&(gap>=threshold["gap"])

def calibrate_gate(pred,gold,maximum,gap,two):
    score_grid=sorted(set([-1e9,1e9,*np.quantile(maximum,np.linspace(0,1,21)).tolist()]))
    gap_grid=sorted(set([-1e9,1e9,*np.quantile(gap,np.linspace(0,1,21)).tolist()])) if two else [-1e9]
    best=None
    for score in score_grid:
        for diff in gap_grid:
            th={"score":score,"gap":diff}
            m=metrics(pred,gold,gate(maximum,gap,th))
            if not m["known_accepted"] or m["known_selective_accuracy"]<.95 or m["oos_recall"]<.90:continue
            key=(m["known_accepted"],m["known_correct"],m["oos_rejected"],score,diff)
            if best is None or key>best[0]:best=(key,th,m)
    if best:return {"threshold":best[1],"validation":best[2]}
    th={"score":1e9,"gap":1e9}
    return {"threshold":th,"validation":metrics(pred,gold,gate(maximum,gap,th))}

def calibration(data,out):
    out.mkdir(parents=True,exist_ok=True)
    if (out/"calibration.json").exists():raise ValueError("fresh calibration directory required")
    train=data["train"];val=data["val"]+data["oos_val"]
    assert len({r[1] for r in train})==150 and all(r[1]!="oos" for r in train)
    start=datetime.now(timezone.utc).isoformat()
    result={"started_at":start,"dataset_sha256":DATA_SHA,"training_rows":len(train),"validation_rows":len(val),
            "environment":{"python":platform.python_version(),"numpy":np.__version__,"scipy":scipy.__version__,"sklearn":sklearn.__version__},"models":{}}
    for mode in MODES:
        m=create(mode);t=time.perf_counter();m.fit([r[0] for r in train],[r[1] for r in train]);train_seconds=time.perf_counter()-t
        model_path=out/f"{mode}.joblib";joblib.dump(m,model_path,compress=3)
        pred,gold,maximum,gap,seconds=predict(m,val)
        result["models"][mode]={"model_sha256":sha(model_path),"serialized_bytes":model_path.stat().st_size,"training_seconds":train_seconds,
                               "validation_inference_seconds":seconds,
                               "dimension":int(m.named_steps["svm"].coef_.shape[1]),
                               "always":metrics(pred,gold,gate(maximum,gap,None)),
                               "score":calibrate_gate(pred,gold,maximum,gap,False),
                               "score_gap":calibrate_gate(pred,gold,maximum,gap,True)}
    result["completed_at"]=datetime.now(timezone.utc).isoformat()
    (out/"calibration.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

def evaluation(data,cal,out):
    start=datetime.now(timezone.utc).isoformat()
    frozen=json.loads((cal/"calibration.json").read_text())
    if frozen["dataset_sha256"]!=DATA_SHA:raise ValueError("wrong calibration dataset")
    out.mkdir(parents=True,exist_ok=True)
    if (out/"report.json").exists():raise ValueError("fresh run directory required")
    rows=data["test"]+data["oos_test"]
    pred_by={}
    result={"started_at":start,"dataset_sha256":DATA_SHA,"calibration_sha256":sha(cal/"calibration.json"),
            "test_rows":len(rows),"environment":frozen["environment"],"models":{}}
    for mode in MODES:
        p=cal/f"{mode}.joblib"
        if sha(p)!=frozen["models"][mode]["model_sha256"]:raise ValueError("frozen model hash mismatch")
        # Models were generated locally by the calibration stage; never load third-party pickle.
        m=joblib.load(p)
        pred,gold,maximum,gap,seconds=predict(m,rows)
        masks={"always":gate(maximum,gap,None)}
        for policy in ("score","score_gap"):
            masks[policy]=gate(maximum,gap,frozen["models"][mode][policy]["threshold"])
        pred_by[mode]=(pred,maximum,gap,masks)
        result["models"][mode]={"inference_seconds":seconds,
                                "serialized_bytes":p.stat().st_size,
                                **{k:metrics(pred,gold,v) for k,v in masks.items()}}
    # Record indexed predictions and gold labels, not original utterances.
    labels=sorted(set(gold.tolist())|{v for mode in MODES for v in pred_by[mode][0]})
    ids={v:i for i,v in enumerate(labels)}
    (out/"labels.json").write_text(json.dumps(labels)+"\n")
    for start_i in range(0,len(rows),500):
        path=out/f"predictions-{start_i//500:02}.jsonl"
        with path.open("w") as f:
            for i in range(start_i,min(start_i+500,len(rows))):
                row=[i,ids[gold[i]]]
                for mode in MODES:
                    pred,maximum,gap,masks=pred_by[mode]
                    row.extend([ids[pred[i]],round(float(maximum[i]),8),round(float(gap[i]),8),int(masks["score"][i]),int(masks["score_gap"][i])])
                f.write(json.dumps(row,separators=(",",":"))+"\n")
    result.update(completed_at=datetime.now(timezone.utc).isoformat(),model="trained sparse linear SVMs; see frozen calibration",wall_power_w=None,total_energy_j=None)
    (out/"report.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

def main():
    p=argparse.ArgumentParser();p.add_argument("stage",choices=("calibrate","test"));p.add_argument("--data",type=Path,required=True);p.add_argument("--calibration",type=Path,required=True);p.add_argument("--out",type=Path)
    a=p.parse_args()
    d=dataset(a.data)
    if a.stage=="calibrate":calibration(d,a.calibration)
    else:
        if a.out is None:p.error("--out required for test")
        evaluation(d,a.calibration,a.out)
if __name__=="__main__":main()
