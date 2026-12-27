"""Screen a finite procedure library globally before full fitting; challenge release."""
from __future__ import annotations
import argparse,json,time
from pathlib import Path
import numpy as np
from tools.x335_guarded_transfer import CANDIDATES, MAX_FITS, RELEASE, SUCCESS, fixture, fit, hidden, choose, raw, order, r

ARMS=("reset","guarded","screen_global","screen_prior")
SEEDS=range(337000,337064)
SAMPLE=12
FULL=8
def screened(task,seed,step,prior,scoped):
    # Screen on 12 training points, not the development or release witness.
    ordered=order(seed,step);train=task["train"][:SAMPLE];y=task["yt"][:SAMPLE];yc=y-y.mean()
    # Cheap vectorized fit scores. Charge every candidate x sample even if vectorized.
    z=np.column_stack([raw(f,train[:,i]) for f,i in ordered]);z-=z.mean(axis=0)
    z2=np.sum(z*z,axis=0);dot=yc@z
    mse=(np.dot(yc,yc)-dot**2/np.maximum(1e-12,z2))/max(1e-8,np.dot(yc,yc))
    ranking=sorted(zip(ordered,mse),key=lambda x:x[1])
    selected=[x[0] for x in ranking[:FULL]]
    prior_used=False
    if scoped and prior is not None:
        own=[x for x in ranking if x[0][0]==prior]
        if own[0][1]<=ranking[0][1]+.05:
            head=[x[0] for x in own[:4]]
            selected=(head+[x[0] for x in ranking if x[0] not in head])[:FULL];prior_used=True
    fits=[fit(task,c) for c in selected]
    first=next((i+1 for i,m in enumerate(fits) if m[3]<=RELEASE),None)
    return min(fits,key=lambda m:m[3]),fits,first,prior_used

def evaluate():
    rows=[];timing={a:0. for a in ARMS};fixture_cpu=score_cpu=0.;start=time.perf_counter()
    for seed in SEEDS:
        priors={a:None for a in ARMS}
        for step in range(6):
            t=time.process_time();task=fixture(seed,step);witness=task["extra"][:8].copy();wy=task["ye"][:8].copy()
            task["extra"]=task["extra"][8:];task["ye"]=task["ye"][8:];fixture_cpu+=time.process_time()-t
            picks={}
            for arm in ARMS:
                t=time.process_time();prior=priors[arm];screened_rows=0;prior_used=False
                if step==0 or arm in ("reset","guarded"):
                    best,models,first,early=choose(task,seed,step,"reset" if arm=="reset" else "guarded",prior)
                else:
                    best,models,first,prior_used=screened(task,seed,step,prior,arm=="screen_prior");early=False;screened_rows=len(CANDIDATES)*SAMPLE
                release=best[3]<=RELEASE
                priors[arm]=best[0][0] if release or arm=="reset" else None
                # Witness only validates selected proposal. It neither selects nor
                # updates priors, so pre/post release use identical learned state.
                witness_error=None
                if release:
                    (f,i),scale,offset,_=best
                    witness_error=float(np.mean((offset+scale*raw(f,witness[:,i])-wy)**2)/task["denom"])
                passed=release and witness_error<=RELEASE
                timing[arm]+=time.process_time()-t
                picks[arm]=(prior,best,models,first,early,screened_rows,prior_used,release,witness_error,passed)
            t=time.process_time()
            for arm,(prior,best,models,first,early,screened_rows,prior_used,release,witness_error,passed) in picks.items():
                held,extra=hidden(task,best);err=max(held,extra);ok=err<=SUCCESS
                rows.append(dict(seed=seed,step=step,arm=arm,truth=task["family"],prior=prior,prior_used=prior_used,selected=list(best[0]),fits=len(models),screen_rows=screened_rows,work_rows=screened_rows+len(models)*80+8*int(release),first_dev_accept=first,early=early,dev=r(best[3]),witness=r(witness_error) if witness_error is not None else None,held=r(held),extra=r(extra),correct=bool(ok),dev_release=bool(release),witness_release=bool(passed),false_dev_release=bool(release and not ok),false_witness_release=bool(passed and not ok),good_dev_release=bool(release and ok),good_witness_release=bool(passed and ok)))
            score_cpu+=time.process_time()-t
    return rows,dict(decision_cpu_s=timing,fixture_cpu_s=fixture_cpu,scoring_cpu_s=score_cpu,wall_s=time.perf_counter()-start,numpy=np.__version__)
def summarize(rows):
    by={}
    for arm in ARMS:
        by[arm]={}
        for name,steps in (("transfer",range(1,6)),("repeat",(1,2,4)),("shift",(3,)),("out_of_library",(5,)),("warmup",(0,))):
            s=[x for x in rows if x["arm"]==arm and x["step"] in steps]
            by[arm][name]={"tasks":len(s),**{k:sum(x[k] for x in s) for k in ("correct","fits","screen_rows","work_rows","prior_used","dev_release","witness_release","false_dev_release","false_witness_release","good_dev_release","good_witness_release")}}
    gates={}
    for arm in ("screen_global","screen_prior"):
        a=by[arm];b=by["guarded"];z=by["reset"];g=a["transfer"]
        gates[arm]=dict(transfer_correct=g["correct"]>=b["transfer"]["correct"],shift_gain=a["shift"]["correct"]>=b["shift"]["correct"]+10,shift_vs_reset=a["shift"]["correct"]>=z["shift"]["correct"],work_budget=g["work_rows"]<=z["transfer"]["work_rows"],zero_false_witness=g["false_witness_release"]==0,preserve_good_release=g["good_witness_release"]>=.95*g["good_dev_release"],out_of_library_zero_release=a["out_of_library"]["witness_release"]==0)
    return dict(arms=by,gates=gates,rows=len(rows))
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args()
    rows,timing=evaluate();report=summarize(rows);a.output.mkdir(parents=True,exist_ok=True)
    if a.audit:
        old=[json.loads(l) for l in (a.output/"rows.jsonl").read_text().splitlines()];prev=json.loads((a.output/"report.json").read_text());assert old==rows and all(prev[k]==report[k] for k in report)
        (a.output/"audit.json").write_text(json.dumps(dict(verified_rows=len(rows),verified_fits=sum(x["fits"] for x in rows),verified_candidate_rows=sum(x["work_rows"] for x in rows)),indent=2)+"\n")
    else:
        (a.output/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows));(a.output/"report.json").write_text(json.dumps({**report,"timing":timing},indent=2)+"\n")
    print(json.dumps(report,indent=2))
if __name__=="__main__":main()
