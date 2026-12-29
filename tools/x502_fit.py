"""Fit candidate scorers using development labels; write held-out predictions only."""
import argparse
import collections
import gzip
import hashlib
import json
import math
import time
from pathlib import Path

import numpy as np
from scipy.optimize import minimize
from scipy.special import logsumexp
import pyarrow.parquet as pq

BASES={"raw":0,"shrink":1,"subject":5,"domain":6,"lexical":7}
L2=(.001,.01,.1,1.)
TEMPS=(.125,.25,.5,1.,2.,4.,8.)
CLIP=1e-15


def data_sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def softmax(a, temp=1.):
    a=np.asarray(a,dtype=np.float64)/temp
    return np.exp(a-logsumexp(a))


def label_records(selection, rows, root, roles):
    selected={r["id"]:r for r in rows if r["arm"] in roles}
    labels={}
    allowed={"train","validation"} if "shifted" not in roles else {"test"}
    if "shifted" in roles and roles!={"shifted"}:
        raise ValueError("test labels must be isolated")
    for f in selection["shards"]:
        if f["split"] not in allowed:continue
        p=root/f["split"]/Path(f["path"]).name
        if data_sha(p)!=f["sha256"]:raise ValueError("changed source")
        for batch in pq.ParquetFile(p).iter_batches(batch_size=1024,columns=["id","target","gold_label","probability_implied_label"]):
            for raw in batch.to_pylist():
                rid=raw["id"]
                if rid not in selected:continue
                if rid in labels:raise ValueError("duplicate label")
                row=selected[rid]
                ids=[c["id"] for c in row["candidates"]]
                t=raw["target"]
                if isinstance(t,str):t=json.loads(t)
                if not isinstance(t,dict) or set(t)!=set(ids):raise ValueError("target schema")
                v=np.array([t[i] for i in ids],dtype=np.float64)
                if not np.isfinite(v).all() or (v<0).any() or (v>1).any() or abs(v.sum()-1)>1e-8 or np.max(np.abs(v*10000-np.rint(v*10000)))>1e-7:
                    raise ValueError("invalid target distribution")
                if raw["gold_label"] not in ids or ids[int(np.argmax(v))]!=raw["probability_implied_label"]:
                    raise ValueError("invalid stored label")
                labels[rid]=(ids.index(raw["gold_label"]),v,raw["probability_implied_label"])
    if set(labels)!=set(selected):raise ValueError("missing labels")
    return labels


def array(row): return np.array([c["x"] for c in row["candidates"]],dtype=np.float64)

def choice(p):
    best=np.flatnonzero(np.isclose(p,np.max(p),rtol=0,atol=1e-12))
    return int(best[0]) if len(best)==1 else None

def nll(p,y): return -math.log(max(float(p[y]),CLIP))


def evaluate(rows,labels,score,temp=1.):
    pairs=[(softmax(score(array(r)),temp),labels[r["id"]][0]) for r in rows]
    return (sum(choice(p)==y for p,y in pairs)/len(pairs),
            sum(nll(p,y) for p,y in pairs)/len(pairs))


def fit_one(train,labels,kind,l2,mean,sd):
    xs=[(array(r)-mean)/sd for r in train]
    targets=[]
    for r in train:
        y,v,_=labels[r["id"]];g=np.eye(len(v))[y]
        targets.append({"gold":g,"soft":v,"blend":.5*(v+g)}[kind])
    # pad ragged candidate sets with mask; no padded option probability.
    n=len(xs);w=xs[0].shape[1]
    x=np.zeros((n,8,w));t=np.zeros((n,8));mask=np.zeros((n,8),bool)
    for i,(z,v) in enumerate(zip(xs,targets)):
        k=len(z);x[i,:k]=z;t[i,:k]=v;mask[i,:k]=True
    def objective(beta):
        logits=np.einsum("nkd,d->nk",x,beta)
        z=np.where(mask,logits,-np.inf)
        norm=logsumexp(z,axis=1)
        p=np.exp(z-norm[:,None])
        loss=float(np.mean(norm-(t*logits).sum(axis=1))+.5*l2*np.dot(beta,beta))
        grad=np.einsum("nk,nkd->d",p-t,x)/n+l2*beta
        return loss,grad
    opt=minimize(objective,np.zeros(w),jac=True,method="L-BFGS-B",options={"maxiter":200,"ftol":1e-12,"gtol":1e-8})
    if not opt.success or not np.isfinite(opt.x).all():
        raise ValueError("optimizer failed: "+str(opt.message))
    return opt.x


def score_func(spec):
    if spec["type"]=="baseline":
        j=BASES[spec["name"]];return lambda x:x[:,j]
    mean=np.array(spec["mean"]);sd=np.array(spec["sd"]);beta=np.array(spec["beta"])
    return lambda x:((x-mean)/sd)@beta


def fit_and_predict(rows,labels):
    parts={r:[x for x in rows if x["arm"]==r] for r in ("train","tuning","calibration","shifted")}
    # Label firewall: this stage accepts development labels and rejects test.
    if set(labels)!={r["id"] for k in ("train","tuning","calibration") for r in parts[k]}:
        raise ValueError("non-development labels present")
    fit_start=time.process_time()
    baselines=[]
    for name in BASES:
        spec={"name":name,"type":"baseline"}
        a,l=evaluate(parts["tuning"],labels,score_func(spec))
        baselines.append({**spec,"tune_accuracy":a,"tune_nll":l})
    incumbent=sorted(baselines,key=lambda s:(-s["tune_accuracy"],s["tune_nll"],list(BASES).index(s["name"])))[0]
    pooled=np.concatenate([array(r) for r in parts["train"]]);mean=pooled.mean(0);sd=pooled.std(0);sd[sd<1e-12]=1
    learned=[]
    for kind in ("gold","soft","blend"):
        for l2 in L2:
            beta=fit_one(parts["train"],labels,kind,l2,mean,sd)
            spec={"type":"learned","name":kind+"-"+str(l2),"kind":kind,"l2":l2,"mean":mean.tolist(),"sd":sd.tolist(),"beta":beta.tolist()}
            a,l=evaluate(parts["tuning"],labels,score_func(spec))
            learned.append({**spec,"tune_accuracy":a,"tune_nll":l})
    challenger=sorted(learned,key=lambda s:(-s["tune_accuracy"],s["tune_nll"],-s["l2"],("gold","soft","blend").index(s["kind"])))[0]
    # Descriptive arm for each objective, selected only on tuning.
    arms=[dict(x) for x in baselines]+[dict(sorted([s for s in learned if s["kind"]==k],key=lambda s:(-s["tune_accuracy"],s["tune_nll"],-s["l2"]))[0]) for k in ("gold","soft","blend")]
    for spec in arms:
        f=score_func(spec)
        spec["temperature"]=min(TEMPS,key=lambda t:(evaluate(parts["calibration"],labels,f,t)[1],abs(math.log(t))))
        p=[softmax(f(array(r)),spec["temperature"]) for r in parts["calibration"]]
        # fixed coverage report thresholds; not an authority threshold
        spec["calibration"]={"accuracy":float(np.mean([choice(q)==labels[r["id"]][0] for r,q in zip(parts["calibration"],p)])),
                             "nll":float(np.mean([nll(q,labels[r["id"]][0]) for r,q in zip(parts["calibration"],p)]))}
    fit_cpu=time.process_time()-fit_start
    preds=[]
    timings={}
    for spec in arms:
        f=score_func(spec);t=spec["temperature"]
        for r in parts["shifted"]:
            x=array(r);p=softmax(f(x),t);k=len(p)
            for order in (list(range(k-1,-1,-1)),list(range(1,k))+[0]):
                q=softmax(f(x[order]),t)
                if not np.allclose(q,p[order],rtol=0,atol=1e-10):raise ValueError("permutation scores changed")
            receipt={"row":r["id"],"group":r["group"],"cluster":r["cluster"],"question":r["question"],"arm":spec["name"],
                     "candidate_ids":[c["id"] for c in r["candidates"]],"semantic":[c["semantic"] for c in r["candidates"]],
                     "p":p.tolist(),"pick":choice(p)}
            receipt["digest"]=hashlib.sha256(json.dumps(receipt,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            preds.append(receipt)
        # Common precomputed features; single row scorer only, not end-to-end.
        xs=[array(r) for r in parts["shifted"]]
        samples=[]
        for _ in range(5):
            start=time.process_time_ns()
            for x in xs:
                s=time.process_time_ns();softmax(f(x),t);samples.append(time.process_time_ns()-s)
            # elapsed includes same Python loop for all arms
        timings[spec["name"]]={"cpu_seconds":sum(samples)/1e9,"p95_ms":float(np.percentile(samples,95)/1e6),"calls":len(samples)}
    specs={"incumbent":incumbent["name"],"challenger":challenger["name"],"arms":arms,
           "fit_candidates":learned,"fit_cpu_seconds":fit_cpu,"timing":timings}
    return specs,preds


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("selection",type=Path);p.add_argument("features",type=Path)
    p.add_argument("root",type=Path);p.add_argument("out",type=Path);a=p.parse_args()
    rows=json.loads(gzip.decompress(a.features.read_bytes()));selection=json.loads(a.selection.read_text())
    labs=label_records(selection,rows,a.root,{"train","tuning","calibration"})
    model,preds=fit_and_predict(rows,labs)
    a.out.mkdir(parents=True,exist_ok=True)
    (a.out/"model.json").write_text(json.dumps(model,indent=2)+"\n")
    raw=json.dumps(preds,separators=(",",":")).encode()
    (a.out/"predictions.json.gz").write_bytes(gzip.compress(raw,mtime=0))
    (a.out/"prediction.sha256").write_text(hashlib.sha256(raw).hexdigest()+"\n")
    print(json.dumps({"incumbent":model["incumbent"],"challenger":model["challenger"],"fit_cpu":model["fit_cpu_seconds"],"predictions":len(preds)}))
