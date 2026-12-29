"""Predict test failures on unseen ProgramBench families; no test execution or skipping."""
import argparse
import collections
import gzip
import hashlib
import json
import math
import re
import time
from pathlib import Path

import numpy as np
import pyarrow.parquet as pq
from scipy.optimize import minimize
from scipy.special import expit
from x503_program_preflight import digest

TOKEN = re.compile(r"[A-Za-z_][A-Za-z_0-9]*|\d+")
MAX_ENV = 262144
MAX_TEST = 16384

def tokens(text):
    return set(TOKEN.findall(text.casefold()))
def bounded(text, cap):
    return text if len(text)<=cap else text[:cap//2]+text[-cap//2:]
def text_feats(s):
    return [math.log1p(len(s)),math.log1p(len(tokens(s))),math.log1p(s.count("\n")),
            math.log1p(sum(c.isdigit() for c in s)),math.log1p(s.count("`")),
            math.log1p(s.count('"')+s.count("'"))]
def prepare_env(env):
    # Two distinct headings must appear in order. Ambiguous sources remain intact as data.
    head = "\n# Implementation under test\n"
    end = "\n# Execution context\n"
    if env.count(head)==1 and env.count(end)==1 and env.index(head)<env.index(end):
        doc, rest=env.split(head,1); code, context=rest.split(end,1)
    else:
        doc,code,context="",env,""
    code=bounded(code,MAX_ENV); doc=bounded(doc,MAX_ENV); context=bounded(context,MAX_ENV)
    return [tokens(code), tokens(doc), tokens(context)],text_feats(code)
def features(obj, source):
    sets, ef=source; obj=bounded(obj,MAX_TEST); ot=tokens(obj)
    ov=[]
    for st in sets:
        inter=len(ot&st)
        ov.extend([inter/max(1,len(ot)),inter/max(1,len(st)),inter/max(1,len(ot|st))])
    return text_feats(obj)+ef+ov

def read_rows(shard, root, columns):
    # File hash before every stage; no trust in row receipts without source.
    p=root/shard["path"]
    if digest(p.read_bytes())!=shard["sha256"]:
        raise ValueError("source changed")
    return pq.ParquetFile(p).read(columns=columns).to_pylist()

def extract(selection,audit,root):
    bystem={f["stem"]:f for f in selection["shards"]}
    result=[]
    for a in audit["records"]:
        if a["unique_tests"]<8:continue
        wanted={rid:obj for obj,rid in a["selected_rows"]}
        rows=read_rows(bystem[a["stem"]],root,["id","env","objective"])
        entries=[]; state=None
        for r in rows:
            if r["id"] not in wanted:continue
            if digest(r["env"].encode())!=a["selected_env"] or digest(" ".join(r["objective"].split()).casefold().encode())!=wanted[r["id"]]:
                raise ValueError("source identity")
            if state is None:state=prepare_env(r["env"])
            entries.append([r["id"],wanted[r["id"]],features(r["objective"],state)])
        if len(entries)!=len(wanted):raise ValueError("missing source")
        result.append({"stem":a["stem"],"family":a["family"],"arm":a["arm"],"rows":sorted(entries)})
    return result

def gold(selection,groups,root,arms):
    bystem={f["stem"]:f for f in selection["shards"]}
    output={}
    for g in groups:
        if g["arm"] not in arms:continue
        rows=read_rows(bystem[g["stem"]],root,["id","gold_label"])
        wanted={r[0] for r in g["rows"]}
        vals={}
        for r in rows:
            if r["id"] not in wanted:continue
            if r["gold_label"] not in ("true","false"):raise ValueError("unexpected label")
            vals[r["id"]]=int(r["gold_label"]=="false")
        if set(vals)!=wanted:raise ValueError("missing gold")
        output[g["stem"]]=vals
    return output

def train(groups,labels,idx,penalty):
    xs=[];ys=[];weights=[]
    for g in groups:
        if g["arm"]!="fit":continue
        for rid,_,f in g["rows"]:
            xs.append([f[i] for i in idx]);ys.append(labels[g["stem"]][rid]);weights.append(1/len(g["rows"]))
    x=np.array(xs);y=np.array(ys);w=np.array(weights);w=w/w.sum()
    mean=np.average(x,axis=0,weights=w)
    std=np.sqrt(np.average((x-mean)**2,axis=0,weights=w));std=np.maximum(std,1e-8)
    z=np.column_stack([np.ones(len(x)),(x-mean)/std])
    def loss(beta):
        logits=z@beta
        v=np.logaddexp(0,logits)-y*logits
        l=np.dot(w,v)+penalty*np.dot(beta[1:],beta[1:])/2
        grad=z.T@(w*(expit(logits)-y));grad[1:]+=penalty*beta[1:]
        return l,grad
    opt=minimize(loss,np.zeros(z.shape[1]),jac=True,method="L-BFGS-B",options={"maxiter":200,"ftol":1e-11})
    if not opt.success:raise ValueError(str(opt.message))
    return {"idx":idx,"mean":mean.tolist(),"std":std.tolist(),"beta":opt.x.tolist(),"penalty":penalty}

def predict(g,model):
    if isinstance(model,str):
        if model=="hash":return [0.0]*len(g["rows"])
        if model=="length":return [r[2][0] for r in g["rows"]]
        if model=="missing":return [-r[2][12] for r in g["rows"]]
        if model=="doc-missing":return [-r[2][15] for r in g["rows"]]
        raise ValueError(model)
    x=np.array([r[2] for r in g["rows"]])[:,model["idx"]]
    return (np.column_stack([np.ones(len(x)),(x-model["mean"])/model["std"]])@model["beta"]).tolist()

def priority(g,scores):
    if len(scores)!=len(g["rows"]) or not all(math.isfinite(x) for x in scores):
        raise ValueError("bad scores")
    order=sorted(range(len(scores)),key=lambda i:(-round(scores[i],10),digest(("X503-tie|"+g["rows"][i][1]).encode())))
    return [g["rows"][i][0] for i in order]
def metrics(groups,predictions,labels,arm):
    detail={}
    for g in groups:
        if g["arm"]!=arm:continue
        label=labels[g["stem"]]; ordering=predictions[g["stem"]]
        if set(ordering)!=set(label) or len(ordering)!=len(label):raise ValueError("not permutation")
        failures=sum(label.values()); k=(len(ordering)+3)//4
        found=sum(label[rid] for rid in ordering[:k])
        detail[g["stem"]]={"n":len(label),"budget":k,"failures":failures,"found":found,
           "recall":found/failures if failures else None,"first_failure":next((i+1 for i,r in enumerate(ordering) if label[r]),None)}
    vals=[r["recall"] for r in detail.values() if r["recall"] is not None]
    return {"recall_macro":float(np.mean(vals)) if vals else None,
       "failing_families":len(vals),"found":sum(r["found"] for r in detail.values()),
       "failures":sum(r["failures"] for r in detail.values()),"budget":sum(r["budget"] for r in detail.values()),"detail":detail}

def all_preds(groups,model,arm):
    return {g["stem"]:priority(g,predict(g,model)) for g in groups if g["arm"]==arm}

def fit(selection,groups,root,out):
    if len({g["family"] for g in groups})!=len(groups):raise ValueError("duplicate family")
    dev=gold(selection,groups,root,{"fit","tune"})
    fit_start=time.process_time()
    # Family-constant env-only ranking collapses to hashed ties.
    candidates={k:k for k in ["hash","length","missing","doc-missing"]}
    for name, idx in [("objective",list(range(6))),("doc",list(range(6))+list(range(15,18))),
                      ("full",list(range(21)))]:
        for penalty in [.001,.01,.1,1.0]:
            candidates[f"{name}-{penalty}"]=train(groups,dev,idx,penalty)
    evals={k:metrics(groups,all_preds(groups,m,"tune"),dev,"tune")["recall_macro"] for k,m in candidates.items()}
    base=max((k for k in candidates if not k.startswith("full-")),key=lambda k:(evals[k],k))
    challenger=max((k for k in candidates if k.startswith("full-")),key=lambda k:(evals[k],k))
    fit_cpu=time.process_time()-fit_start
    out.mkdir(parents=True,exist_ok=True)
    payload={"incumbent":base,"challenger":challenger,"tune":evals,"models":candidates,
       "heldout":{k:all_preds(groups,m,"heldout") for k,m in candidates.items()}}
    b=json.dumps(payload,sort_keys=True,separators=(",",":")).encode()
    (out/"predictions.json.gz").write_bytes(gzip.compress(b,mtime=0))
    (out/"predictions.sha256").write_text(digest(b)+"\n")
    (out/"fit-cpu.json").write_text(json.dumps({"fit_and_tune_cpu_s":fit_cpu})+"\n")
    print(base,challenger,evals)

def score(selection,groups,root,out):
    b=gzip.decompress((out/"predictions.json.gz").read_bytes())
    if digest(b)!=(out/"predictions.sha256").read_text().strip():raise ValueError("predictions altered")
    p=json.loads(b); label=gold(selection,groups,root,{"heldout"})
    m={k:metrics(groups,v,label,"heldout") for k,v in p["heldout"].items()}
    base=m[p["incumbent"]]; challenger=m[p["challenger"]]
    diff=np.array([challenger["detail"][k]["recall"]-v["recall"] for k,v in base["detail"].items() if v["recall"] is not None])
    rng=np.random.default_rng(503)
    ci=np.quantile(diff[rng.integers(len(diff),size=(10000,len(diff)))].mean(axis=1),[.025,.975]).tolist()
    timings={}
    for k in [p["incumbent"],p["challenger"]]:
        samples=[]
        for _ in range(3):
            t=time.process_time();all_preds(groups,p["models"][k],"heldout");samples.append(time.process_time()-t)
        timings[k]=float(np.median(samples))
    ratio=(timings[p["challenger"]]/max(1,challenger["found"]))/(timings[p["incumbent"]]/max(1,base["found"]))
    gates={"scorer_cost":ratio<=2,"family_count":len(base["detail"])>=128 and base["failing_families"]>=80,
           "same_budget":base["budget"]==challenger["budget"],
           "effect":bool(diff.mean()>=.03 and ci[0]>0)}
    report={"incumbent":p["incumbent"],"challenger":p["challenger"],"diff":float(diff.mean()),"ci":ci,"gates":gates,"rank_cpu_s":timings,"rank_cpu_per_publisher_failure_ratio":ratio,"metrics":m}
    (out/"summary.json").write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({**report,"metrics":{k:{a:b for a,b in v.items() if a!="detail"} for k,v in m.items()}},indent=2))

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("stage",choices=["features","fit","score"]);a.add_argument("audit",type=Path)
    a.add_argument("root",type=Path);a.add_argument("out",type=Path);args=a.parse_args()
    s=json.loads((args.audit/"shards.json").read_text());r=json.loads((args.audit/"source-audit.json").read_text())
    if not r["admitted"]:raise SystemExit("source gate failed")
    args.out.mkdir(parents=True,exist_ok=True)
    path=args.out/"features.json.gz"
    if args.stage=="features":
        started=time.process_time();x=extract(s,r,args.root);(args.out/"feature-cpu.json").write_text(json.dumps({"feature_cpu_s":time.process_time()-started})+"\n");b=json.dumps(x,separators=(",",":")).encode()
        path.write_bytes(gzip.compress(b,mtime=0));(args.out/"features.sha256").write_text(digest(b)+"\n")
    else:
        b=gzip.decompress(path.read_bytes())
        if digest(b)!=(args.out/"features.sha256").read_text().strip():raise ValueError("features changed")
        x=json.loads(b)
        (fit if args.stage=="fit" else score)(s,x,args.root,args.out)
