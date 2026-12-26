"""X103 frozen CPU TabICLv2 classification contexts."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import resource
import time
import zipfile
from pathlib import Path
import numpy as np
from sklearn.ensemble import ExtraTreesClassifier, HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score, log_loss, brier_score_loss, balanced_accuracy_score, accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

SEEDS=(1030,1031,1032)
BUDGETS=(32,64,128,256)
ARMS=("prevalence","logistic","extra_trees","hist_gb","tabicl")
BIKE_FIELDS=("season","mnth","hr","holiday","weekday","workingday","weathersit","temp","atemp","hum","windspeed")


def sha(s):
    return hashlib.sha256(s.encode()).hexdigest()


def check_assets(root, manifest):
    for a in json.loads(Path(manifest).read_text())["assets"]:
        p=root/a["file"]
        if p.stat().st_size!=a["size"] or hashlib.sha256(p.read_bytes()).hexdigest()!=a["sha256"]:
            raise ValueError("asset mismatch "+str(p))


def load(root,name):
    with zipfile.ZipFile(root/(name+".zip")) as z:
        filename="winequality-red.csv" if name=="wine" else "hour.csv"
        reader=csv.DictReader(io.TextIOWrapper(z.open(filename),encoding="utf-8"),delimiter=";" if name=="wine" else ",")
        features=[];labels=[];train=[];test=[]
        for i,r in enumerate(reader):
            if name=="wine":
                row=[float(r[k]) for k in reader.fieldnames if k!="quality"]
                y=int(int(r["quality"])>=6)
                key=json.dumps(row,separators=(",",":"))
                is_test=int(sha("X103-wine-group:"+key)[:8],16)%5==0
            else:
                row=[float(r[k]) for k in BIKE_FIELDS]
                y=int(int(r["cnt"])>=200)
                if r["yr"] not in ("0","1"):raise ValueError("year")
                is_test=r["yr"]=="1"
            features.append(row);labels.append(y)
            (test if is_test else train).append(i)
    test=sorted(test,key=lambda i:(sha(f"X103-test:{name}:{i}"),i))[:128]
    return np.asarray(features,dtype=np.float64),np.asarray(labels,dtype=int),train,test


def support(train,name,seed,budget):
    return sorted(train,key=lambda i:(sha(f"X103-support:{name}:{seed}:{i}"),i))[:budget]


def metric(y,p):
    pred=(p>=.5).astype(int)
    return dict(auc=float(roc_auc_score(y,p)),logloss=float(log_loss(y,np.clip(p,1e-15,1-1e-15),labels=[0,1])),
                brier=float(brier_score_loss(y,p)),accuracy=float(accuracy_score(y,pred)),
                balanced_accuracy=float(balanced_accuracy_score(y,pred)))


def model(arm,seed,root):
    if arm=="logistic":return make_pipeline(StandardScaler(),LogisticRegression(C=1,max_iter=1000,solver="lbfgs",random_state=seed))
    if arm=="extra_trees":return ExtraTreesClassifier(n_estimators=128,max_features=1.0,min_samples_leaf=2,n_jobs=1,random_state=seed)
    if arm=="hist_gb":return HistGradientBoostingClassifier(max_iter=100,max_leaf_nodes=15,min_samples_leaf=5,l2_regularization=1,early_stopping=False,random_state=seed)
    if arm=="tabicl":
        from tabicl import TabICLClassifier
        return TabICLClassifier(n_estimators=1,n_jobs=1,device="cpu",use_amp=False,use_fa3=False,
                               kv_cache=False,batch_size=1,model_path=root/"tabicl-classifier-v2-20260212.ckpt",
                               allow_auto_download=False,random_state=seed)


def run(root,manifest,out,timing):
    import torch
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    check_assets(root,manifest)
    receipt=[];rates=[]
    for name in ("wine","bike"):
        X,y,train,test=load(root,name)
        for seed in SEEDS:
            for b in BUDGETS:
                ids=support(train,name,seed,b)
                sx=X[ids];sy=y[ids];tx=X[test];ty=y[test]
                if len(set(sy))!=2 or len(set(ty))!=2:raise ValueError("class absent")
                for arm in ARMS:
                    t=time.perf_counter()
                    estimator=model(arm,seed,root)
                    if estimator is not None:estimator.fit(sx,sy)
                    fit=time.perf_counter()-t
                    def infer():
                        if estimator is None:return np.full(len(test),float(np.mean(sy)),dtype=np.float64)
                        return np.asarray(estimator.predict_proba(tx)[:,1],dtype=np.float64)
                    t=time.perf_counter();p=infer();cold=time.perf_counter()-t
                    t=time.perf_counter();w=infer();warm=time.perf_counter()-t
                    if not np.allclose(p,w,atol=1e-7,rtol=0):raise ValueError("repeat prediction mismatch")
                    if not np.isfinite(p).all() or not ((p>=0)&(p<=1)).all():raise ValueError("probability")
                    row={"dataset":name,"seed":seed,"budget":b,"arm":arm,"support":ids,"test":test,
                         "labels":ty.tolist(),"p":p.tolist(),"metrics":metric(ty,p),"support_bytes":sx.nbytes+sy.nbytes}
                    r={"dataset":name,"seed":seed,"budget":b,"arm":arm,"fit":fit,"cold":cold,"warm":warm,
                       "warm_max_abs":float(np.max(np.abs(w-p))),"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
                    receipt.append(row);rates.append(r)
                    with Path(str(out)+".partial.jsonl").open("a") as f:f.write(json.dumps({"receipt":row,"timing":r},separators=(",",":"))+"\n")
                    del estimator
    Path(out).write_bytes(gzip.compress(json.dumps(receipt,sort_keys=True,separators=(",",":")).encode(),mtime=0))
    Path(timing).write_text(json.dumps(rates,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--assets",type=Path,required=True);p.add_argument("--manifest",required=True);p.add_argument("--out",required=True);p.add_argument("--timing",required=True);args=p.parse_args()
    run(args.assets,args.manifest,args.out,args.timing)
