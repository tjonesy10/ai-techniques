"""Compare scoped procedural reuse against reset and fixed portfolios.

Synthetic, deterministic tabular symbolic regression; no LLM inference.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import math
import time
from pathlib import Path

import numpy as np

FAMILIES=("linear","square","absolute","sine","exponential","hinge")
ARMS=("reset","blind","fixed","guarded")
CANDIDATES=tuple((f,i) for f in FAMILIES for i in range(8))
SEEDS=range(335000,335064)
N_TASKS=6
MAX_FITS=16
RELEASE=.01
SUCCESS=.025
def hx(s):return hashlib.sha256(s.encode()).hexdigest()
def raw(f,x):
    if f=="linear":return x
    if f=="square":return x*x
    if f=="absolute":return np.abs(x)
    if f=="sine":return np.sin(1.5*x)
    if f=="exponential":return np.exp(.6*x)
    if f=="hinge":return np.maximum(x-.2,0)
    raise ValueError(f)
def true_label(f,i,j,scale,intercept,X):
    # Independent scalar oracle, used only for fixture generation.
    def fn(z):
        if f=="linear":return z
        if f=="square":return z**2
        if f=="absolute":return abs(z)
        if f=="sine":return math.sin(1.5*z)
        if f=="exponential":return math.exp(.6*z)
        if f=="hinge":return max(0,z-.2)
        raise ValueError(f)
    return np.array([intercept+scale*(a[i]*a[j] if f=="interaction" else fn(a[i])) for a in X])
def fixture(seed,step):
    rng=np.random.default_rng(seed*101+step)
    first=FAMILIES[seed%6]
    second=FAMILIES[(seed%6+1+(seed//6)%5)%6]
    f=first if step<3 else second if step<5 else "interaction"
    i,j=map(int,rng.choice(8,2,replace=False))
    scale=float(rng.uniform(.8,2.5)*rng.choice([-1,1]));offset=float(rng.uniform(-2,2))
    t=rng.uniform(-1,1,(48,8));v=rng.uniform(-1,1,(32,8));h=rng.uniform(-1,1,(64,8));e=rng.uniform(1,2.6,(64,8))*rng.choice([-1,1],(64,8))
    yt,yv,yh,ye=[true_label(f,i,j,scale,offset,a) for a in (t,v,h,e)]
    denom=max(1e-8,float(np.var(yt)))
    # Fixed noise relative to clean training target standard deviation.
    yt+=rng.normal(0,.025*math.sqrt(denom),len(yt));yv+=rng.normal(0,.025*math.sqrt(denom),len(yv))
    return dict(family=f,feature=i,train=t,dev=v,held=h,extra=e,yt=yt,yv=yv,yh=yh,ye=ye,denom=denom)
def fit(task,candidate):
    f,i=candidate
    x=raw(f,task["train"][:,i])
    yc=task["yt"];xm=float(x.mean());ym=float(yc.mean());xx=x-xm
    scale=float(np.dot(xx,yc-ym)/max(1e-12,np.dot(xx,xx)));offset=ym-scale*xm
    pred=offset+scale*raw(f,task["dev"][:,i])
    dev=float(np.mean((pred-task["yv"])**2)/task["denom"])
    return (candidate,scale,offset,dev)
def hidden(task,model):
    (f,i),scale,offset,_=model
    losses=[]
    for a,y in (("held","yh"),("extra","ye")):
        pred=offset+scale*raw(f,task[a][:,i])
        losses.append(float(np.mean((pred-task[y])**2)/task["denom"]))
    return tuple(losses)
def order(seed,step):return sorted(CANDIDATES,key=lambda c:hx(f"x335:{seed}:{step}:{c}"))
def choose(task,seed,step,arm,prior):
    initial=order(seed,step)
    if step==0:
        queue=initial
    elif arm=="reset" or prior is None:
        queue=initial[:MAX_FITS]
    else:
        head=[c for c in initial if c[0]==prior]
        tail=[c for c in initial if c[0]!=prior]
        queue=head if arm=="blind" else (head+tail)[:MAX_FITS]
    fitted=[];first=None;early=False
    for c in queue:
        m=fit(task,c);fitted.append(m)
        if first is None and m[3]<=RELEASE:first=len(fitted)
        # Only guarded reuse may stop, after testing the complete prior family.
        if arm=="guarded" and step>0 and prior is not None and len(fitted)==8:
            if min(x[3] for x in fitted)<=RELEASE:
                early=True;break
    best=min(fitted,key=lambda m:m[3])
    return best,fitted,first,early
def r(x):return round(float(x),12)
def evaluate():
    rows=[];cpu={a:0. for a in ARMS};start=time.perf_counter();fixture_cpu=0.;scoring_cpu=0.
    for seed in SEEDS:
        priors={a:None for a in ARMS}
        for step in range(N_TASKS):
            st=time.process_time();task=fixture(seed,step);fixture_cpu+=time.process_time()-st
            # Choices never see held-out labels before the prior is updated.
            picks={}
            for arm in ARMS:
                st=time.process_time();prior=priors[arm]
                best,fitlist,first,early=choose(task,seed,step,arm,prior)
                priors[arm]=best[0][0] if arm!="guarded" or best[3]<=RELEASE else None
                cpu[arm]+=time.process_time()-st
                picks[arm]=(prior,best,fitlist,first,early)
            st=time.process_time()
            for arm,(prior,best,fitlist,first,early) in picks.items():
                held,extra=hidden(task,best)
                maxerr=max(held,extra)
                regret=maxerr-min(max(hidden(task,x)) for x in fitlist)
                rows.append(dict(seed=seed,step=step,arm=arm,truth=task["family"],true_feature=task["feature"],prior=prior,selected=list(best[0]),fits=len(fitlist),first_dev_accept=first,early=early,dev=r(best[3]),held=r(held),extra=r(extra),regret=r(regret),correct=bool(maxerr<=SUCCESS),released=bool(best[3]<=RELEASE),false_release=bool(best[3]<=RELEASE and maxerr>SUCCESS)))
            scoring_cpu+=time.process_time()-st
    return rows,dict(decision_cpu_s=cpu,fixture_cpu_s=fixture_cpu,scoring_cpu_s=scoring_cpu,wall_s=time.perf_counter()-start,numpy=np.__version__)
def summarize(rows):
    by={}
    for a in ARMS:
        cohort=[x for x in rows if x["arm"]==a and x["step"]>0]
        by[a]={}
        for name,steps in (("all",range(1,6)),("repeat",(1,2,4)),("shift",(3,)),("out_of_library",(5,))):
            s=[x for x in cohort if x["step"] in steps]
            by[a][name]=dict(tasks=len(s),correct=sum(x["correct"] for x in s),fits=sum(x["fits"] for x in s),first_dev_accept=sum(x["first_dev_accept"] is not None for x in s),mean_first_dev_fit=r(np.mean([x["first_dev_accept"] or MAX_FITS+1 for x in s])),released=sum(x["released"] for x in s),false_release=sum(x["false_release"] for x in s),early=sum(x["early"] for x in s),mean_regret=r(np.mean([x["regret"] for x in s])))
        warm=[x for x in rows if x["arm"]==a and x["step"]==0]
        by[a]["warmup"]=dict(tasks=len(warm),fits=sum(x["fits"] for x in warm),correct=sum(x["correct"] for x in warm))
    g=by["guarded"];f=by["fixed"];b=by["reset"]
    gates=dict(guarded_vs_fixed_correct=g["all"]["correct"]>=f["all"]["correct"]-2,guarded_fits_saving=g["all"]["fits"]<=.9*f["all"]["fits"],shift_vs_reset=g["shift"]["correct"]>=b["shift"]["correct"],zero_false_release=g["all"]["false_release"]==0,repeat_vs_reset=g["repeat"]["correct"]>=b["repeat"]["correct"])
    return dict(arms=by,gates=gates,rows=len(rows))
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");args=p.parse_args()
    rows,timing=evaluate();report=summarize(rows);args.output.mkdir(parents=True,exist_ok=True)
    if args.audit:
        old=[json.loads(x) for x in (args.output/"rows.jsonl").read_text().splitlines()]
        prior=json.loads((args.output/"report.json").read_text());assert rows==old and all(report[k]==prior[k] for k in report)
        (args.output/"audit.json").write_text(json.dumps({"verified_rows":len(rows),"verified_fits":sum(x["fits"] for x in rows)},indent=2)+"\n")
    else:
        (args.output/"rows.jsonl").write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in rows))
        (args.output/"report.json").write_text(json.dumps({**report,"timing":timing},indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
