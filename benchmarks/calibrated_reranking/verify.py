"""Recompute frozen threshold selection, gold labels and all count matrices."""
import argparse,json,random
from collections import Counter
from hashlib import sha256
from pathlib import Path
from copy import deepcopy
SHA="36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0"
METHODS=("svm","nearest","logistic")
def load(p):return [json.loads(x) for x in p.read_text().splitlines()]
def tally(gold,preds):
    c=Counter()
    for g,p in zip(gold,preds):
        if g=="oos":c["oos_refused" if p=="oos" else "oos_false"]+=1
        elif p=="oos":c["known_abstain"]+=1
        elif p==g:c["known_correct"]+=1
        else:c["known_wrong"]+=1
    return dict(c)

def matrix(rows,thresholds):
    gold=[r["gold"] for r in rows];res={}
    for m in METHODS:
        for t in ("0.5","0.9"):
            res[m+"-"+t]=tally(gold,[r[m][0] if r[m][1]>=thresholds[m][t] else "oos" for r in rows])
    return res

def check(data,cal,gate,rows,sel,models,prior):
    test=data["test"]+data["oos_test"];val=data["val"]+data["oos_val"]
    for r in gate:assert r["index"]%2==1 and r["gold"]==val[r["index"]][1]
    assert len(gate)==cal["gate_n"]
    # Independent exhaustive threshold enumeration from validation predictions.
    for m in METHODS:
        for t in ("0.5","0.9"):
            candidates=[]
            for v in [-1e9,*{r[m][1] for r in gate},1e9]:
                c=tally([r["gold"] for r in gate],[r[m][0] if r[m][1]>=v else "oos" for r in gate])
                a,b=c.get("known_correct",0),c.get("known_wrong",0);o=c.get("oos_refused",0)
                if a+b and a/(a+b)>=.8 and o>=float(t)*sum(r["gold"]=="oos" for r in gate):
                    candidates.append((a,-b,o,v))
            expected=max(candidates)[-1] if candidates else 1e9
            assert expected==cal["thresholds"][m][t]
    assert sorted(prior)==sel["prior_indices"] and len(prior)==48
    by={}
    for r in rows:
        i=r["index"];assert i not in by and i not in prior and r["gold"]==test[i][1]
        assert len(set(r["top3"]))==3 and r["svm"][0]==r["top3"][0] and r["svm"][1]<0.15279597322712674
        assert all(r[m][0] in r["top3"] for m in METHODS);by[i]=r
    ids=[]
    for a,b in ((0,4500),(4500,5500)):
        s=[i for i in sorted(by) if a<=i<b];random.Random(3801+a).shuffle(s);ids+=s[:24]
    assert ids==sel["sample"] and len(set(ids))==48
    assert [r["index"] for r in models]==[x for p in zip(ids[:24],ids[24:]) for x in p]
    for r in models:
        i=r["index"];assert r["gold"]==by[i]["gold"] and set(r["options"].values())==set(by[i]["top3"])|{"oos"}
        assert r["model"]==r["options"].get(r["choice"],"oos")
        assert (r.get("timings") or {}).get("cache_n",0)==0
        for l,ex in r["examples"].items():assert l in by[i]["top3"] and len(ex)==2 and all(data["train"][j][1]==l for j in ex)
    sample=[by[i] for i in ids]
    samplecounts=matrix(sample,cal["thresholds"]);samplecounts["qwen"]=tally([r["gold"] for r in models],[r["model"] for r in models])
    for m in METHODS:samplecounts[m+"-forced"]=tally([r["gold"] for r in sample],[r[m][0] for r in sample])
    return {"pool":matrix(rows,cal["thresholds"]),"sample":samplecounts,"pool_n":len(rows),"model_calls":len(models),
     "shortlist_known":sum(r["gold"] in r["top3"] for r in sample),"tokens":sum(r["tokens_evaluated"] for r in models),"generated":sum(r["tokens_predicted"] for r in models),"model_call_seconds":sum(r["wall_seconds"] for r in models)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--cal",type=Path,required=True);p.add_argument("--run",type=Path,required=True);p.add_argument("--prior",type=Path,required=True);a=p.parse_args()
    assert sha256(a.data.read_bytes()).hexdigest()==SHA
    d=json.loads(a.data.read_text());c=json.loads((a.cal/"calibration.json").read_text());g=load(a.cal/"gate_rows.jsonl");r=load(a.run/"cheap_rows.jsonl");s=json.loads((a.run/"selection.json").read_text());m=load(a.run/"model_rows.jsonl");prior=set(json.loads(a.prior.read_text())["sample"])
    result=check(d,c,g,r,s,m,prior)
    for field in ("gold","model"):
        bad=deepcopy(m);bad[0][field]="tampered"
        try:check(d,c,g,r,s,bad,prior)
        except AssertionError:pass
        else:raise AssertionError("tampered log admitted")
    result["controls"]=2;print(json.dumps(result,indent=2))
