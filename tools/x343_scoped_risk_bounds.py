"""Scoped two-stratum selective-risk bounds with separate fit and certification data."""
from __future__ import annotations
import argparse,collections,hashlib,json,math,time
from pathlib import Path
from tools.x339_real_pipeline_transfer import read,norm,h,fixture as x339
from tools.x341_shared_features import fixture as x341
ROOT=Path(__file__).resolve().parents[1]
SALT="x343-scoped-risk-bounds-v1:"
GRID=(.1,.2,.3,.4,.5,.6,.7,.8,.9,.95,.99)
SCORES=("raw","calibrated")
STRATA=("known","oos")
MIXES=(0.,.1,.3,.5,1.)
ALPHA=.05/(len(GRID)*len(SCORES)*len(STRATA)*2)
RISK=.1
MIN_COVERAGE=.2
def fixture(src):
    import itertools
    # Prior X339/X341 experiment text blocks are excluded from every selected split.
    used={norm(r["text"]) for fn in (x339,x341) for t in fn(src) for s in ("train","dev","witness","hidden") for r in t[s]}
    path=src/"clinc.json";assert hashlib.sha256(path.read_bytes()).hexdigest()=="36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0"
    ds=json.loads(path.read_text());counts=collections.Counter(norm(x) for rs in ds.values() for x,y in rs)
    def rows(split):
        return sorted([dict(split=split,idx=i,text=x,label=y,sha=h(x)) for i,(x,y) in enumerate(ds[split]) if norm(x) not in used and counts[norm(x)]==1],key=lambda r:h(SALT+split+str(r["idx"])))
    groups=collections.defaultdict(list)
    for r in rows("train"):groups[r["label"]].append(r)
    assert len(groups)==150 and min(map(len,groups.values()))>=30
    train=list(itertools.chain.from_iterable(groups[k][:30] for k in sorted(groups)))
    known=rows("val");ot=rows("oos_test");ov=rows("oos_val");kt=rows("test")
    assert len(known)>=1500 and len(ot)>=800 and len(ov)>=50 and len(kt)>=1000
    d=dict(train=train,fit_known=known[:500],fit_oos=ov[:50],cert_known=known[500:1500],cert_oos=ot[:400],held_known=kt[:1000],held_oos=ot[400:800])
    ns=[norm(r["text"]) for rs in d.values() for r in rs];assert len(ns)==len(set(ns))==7850 and not used.intersection(ns)
    return d
def manifest(d):return {k:[{f:r[f] for f in ("split","idx","label","sha")} for r in v] for k,v in d.items()}
def bound(k,n,alpha=ALPHA):
    from scipy.stats import beta
    assert 0<=k<=n and n>0 and 0<alpha<1
    return (0. if k==0 else float(beta.ppf(alpha,k,n-k+1)),1. if k==n else float(beta.ppf(1-alpha,k+1,n-k)))
def stats(rows,score,t,cert=False):
    n=len(rows);a=sum(r[score]>=t for r in rows);e=sum(r[score]>=t and not r["correct"] for r in rows)
    res=dict(n=n,accepted=a,wrong=e,correct=a-e,accept_rate=a/n,error_rate=e/n)
    if cert:res.update(lower_accept=bound(a,n)[0],upper_error=bound(e,n)[1])
    return res
def mixture(x,p,cert=False):
    def weighted(k):return (1-p)*x["known"][k]+p*x["oos"][k]
    a,e=weighted("accept_rate"),weighted("error_rate")
    out=dict(coverage=a,error_per_input=e,correct_per_input=a-e,risk=e/a if a else None)
    if cert:
        lower=weighted("lower_accept");upper=weighted("upper_error")
        out.update(lower_coverage=lower,upper_risk=min(1.,upper/lower) if lower>0 else 1.)
    return out
def model_rows(d):
    import numpy as np
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.naive_bayes import MultinomialNB
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import make_pipeline
    timing={};t=time.process_time()
    vec=TfidfVectorizer(ngram_range=(1,2),sublinear_tf=True,max_features=16000)
    X=vec.fit_transform([r["text"] for r in d["train"]])
    clf=MultinomialNB(alpha=.2);clf.fit(X,[r["label"] for r in d["train"]]);timing["train_cpu_s"]=time.process_time()-t
    t=time.process_time();groups={}
    for s,rs in d.items():
        if s=="train":continue
        P=clf.predict_proba(vec.transform([r["text"] for r in rs]));best=P.argmax(axis=1);ordered=np.sort(P,axis=1)
        group=[]
        for i,r in enumerate(rs):
            raw=float(P[i,best[i]]);second=float(ordered[i,-2]);pred=str(clf.classes_[best[i]])
            group.append(dict(split=s,idx=r["idx"],source_split=r["split"],sha=r["sha"],pred=pred,correct=pred==r["label"],raw=raw,margin=raw-second))
        groups[s]=group
    timing["all_inference_cpu_s"]=time.process_time()-t
    def features(rs):return [[math.log(max(1e-12,r["raw"])/max(1e-12,1-r["raw"])),r["margin"]] for r in rs]
    t=time.process_time();fit=groups["fit_known"]+groups["fit_oos"]
    calibrator=make_pipeline(StandardScaler(),LogisticRegression(C=1,solver="liblinear",random_state=343))
    calibrator.fit(features(fit),[int(r["correct"]) for r in fit])
    for rs in groups.values():
        for r,v in zip(rs,calibrator.predict_proba(features(rs))[:,1]):r["calibrated"]=float(v)
    timing["calibration_cpu_s"]=time.process_time()-t
    return groups,timing
def report(groups):
    t=time.process_time();results={}
    for score in SCORES:
        grid=[]
        for threshold in GRID:
            cert={s:stats(groups["cert_"+s],score,threshold,True) for s in STRATA}
            held={s:stats(groups["held_"+s],score,threshold) for s in STRATA}
            grid.append(dict(threshold=threshold,cert=cert,held=held,cert_mix={str(p):mixture(cert,p,True) for p in MIXES},held_mix={str(p):mixture(held,p) for p in MIXES}))
        policies={}
        for name,ps,certified,nominal in (("empirical",(.1,),False,.1),("known_only",(0.,),True,0.),("nominal",(.1,),True,.1),("robust",(0.,.5),True,.1)):
            eligible=[]
            for r in grid:
                a=r["cert_mix"];ok=all(a[str(p)]["coverage"]>=MIN_COVERAGE and (a[str(p)]["upper_risk"] if certified else (a[str(p)]["risk"] if a[str(p)]["risk"] is not None else 1.))<=RISK for p in ps)
                if ok:eligible.append(r)
            best=max(eligible,key=lambda r:(r["cert_mix"][str(nominal)]["coverage"],-r["threshold"])) if eligible else None
            policies[name]=dict(threshold=best["threshold"] if best else None,cert_mix=best["cert_mix"] if best else None,held_mix=best["held_mix"] if best else None,eligible=len(eligible))
        results[score]=dict(grid=grid,policies=policies)
    gates={}
    for s,m in results.items():
        r=m["policies"]["robust"];n=m["policies"]["nominal"];e=m["policies"]["empirical"]
        gates[s]=dict(nominal_nonempty=n["threshold"] is not None,nominal_held_risk=n["threshold"] is not None and n["held_mix"]["0.1"]["risk"] is not None and n["held_mix"]["0.1"]["risk"]<=RISK,
            robust_nonempty=r["threshold"] is not None,robust_held_risk=r["threshold"] is not None and all(r["held_mix"][str(p)]["risk"] is not None and r["held_mix"][str(p)]["risk"]<=RISK for p in (0.,.1,.3,.5)),
            robust_coverage=r["threshold"] is not None and r["held_mix"]["0.1"]["coverage"]>=MIN_COVERAGE,
            robust_errors_vs_empirical=r["threshold"] is not None and e["threshold"] is not None and r["held_mix"]["0.5"]["error_per_input"]<=e["held_mix"]["0.5"]["error_per_input"])
    return dict(alpha_per_bound=ALPHA,global_alpha=.05,grid=GRID,results=results,gates=gates),time.process_time()-t
def main():
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare-only",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    d=fixture(a.source);a.output.mkdir(parents=True,exist_ok=True);m=json.dumps(manifest(d),sort_keys=True,separators=(",",":"))+"\n"
    if a.prepare_only:(a.output/"manifest.json").write_text(m);return
    assert (a.output/"manifest.json").read_text()==m and hashlib.sha256(m.encode()).hexdigest()==(ROOT/"runs/X343-dev-001/manifest.sha256").read_text().strip()
    groups,timing=model_rows(d);r,decision_cpu=report(groups);timing["threshold_search_cpu_s"]=decision_cpu
    rows=[r for rs in groups.values() for r in rs];r["rows"]=len(rows);r["timing"]=timing
    if a.audit:
        assert rows==[json.loads(l) for l in (a.output/"rows.jsonl").read_text().splitlines()]
        old=json.loads((a.output/"report.json").read_text());assert {k:v for k,v in old.items() if k!="timing"}==json.loads(json.dumps({k:v for k,v in r.items() if k!="timing"}))
        (a.output/"audit.json").write_text(json.dumps(dict(verified_rows=len(rows),verified_thresholds=len(GRID)*len(SCORES),verified_bounds=4*len(GRID)*len(SCORES)),indent=2)+"\n")
    else:
        (a.output/"rows.jsonl").write_text("".join(json.dumps(row,sort_keys=True)+"\n" for row in rows));(a.output/"report.json").write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps({k:v for k,v in r.items() if k!="results"},indent=2))
if __name__=="__main__":main()
