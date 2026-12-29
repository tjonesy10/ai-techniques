"""Independent prediction verification and held-out proxy-label scoring."""
import argparse, collections, gzip, hashlib, json, math
from pathlib import Path
import numpy as np
from x502_fit import label_records, BASES


def receipt_digest(r):
    return hashlib.sha256(json.dumps({k:v for k,v in r.items() if k!="digest"},sort_keys=True,separators=(",",":")).encode()).hexdigest()


def independent_p(r,spec):
    scores=[]
    for c in r["candidates"]:
        x=c["x"]
        if spec["type"]=="baseline":score=x[BASES[spec["name"]]]
        else:score=math.fsum((v-m)/d*b for v,m,d,b in zip(x,spec["mean"],spec["sd"],spec["beta"]))
        scores.append(score/spec["temperature"])
    es=[math.exp(x-max(scores)) for x in scores]
    return [e/math.fsum(es) for e in es]


def unique(p):
    ix=[i for i,v in enumerate(p) if abs(v-max(p))<=1e-12]
    return ix[0] if len(ix)==1 else None


def valid_receipt(q,r,spec):
    if q.get("digest")!=receipt_digest(q):return False
    if (q["row"],q["group"],q["cluster"],q["question"],q["arm"])!=(r["id"],r["group"],r["cluster"],r["question"],spec["name"]):return False
    if q["candidate_ids"]!=[c["id"] for c in r["candidates"]] or q["semantic"]!=[c["semantic"] for c in r["candidates"]]:return False
    p=independent_p(r,spec)
    if len(q["p"])!=len(p) or any(not math.isfinite(x) or abs(x-y)>1e-10 for x,y in zip(q["p"],p)):return False
    return q["pick"]==unique(p)


def score(rows,labs,model,pred):
    specs={s["name"]:s for s in model["arms"]}
    rs={r["id"]:r for r in rows if r["arm"]=="shifted"}
    expected={(i,k) for i in rs for k in specs}
    if len(pred)!=len(expected) or {(q["row"],q["arm"]) for q in pred}!=expected:raise ValueError("receipt coverage")
    sums={k:collections.defaultdict(float) for k in specs}
    paired={k:{} for k in specs}
    by_cluster={k:collections.defaultdict(list) for k in specs}
    by_k={k:collections.defaultdict(list) for k in specs}
    confidence={k:collections.defaultdict(list) for k in specs}
    mutations=0
    for q in pred:
        r=rs[q["row"]];k=q["arm"];spec=specs[k]
        if not valid_receipt(q,r,spec):raise ValueError("independent receipt failed")
        for mut in (dict(q,group="0"*64),dict(q,question="1"*64),
                    dict(q,semantic=list(reversed(q["semantic"]))),dict(q,p=[-1.]+q["p"][1:])):
            mut["digest"]=receipt_digest(mut)
            if valid_receipt(mut,r,spec):raise ValueError("corruption accepted")
            mutations+=1
        y,t,_=labs[q["row"]];p=q["p"];ok=int(q["pick"]==y)
        d=sums[k];d["count"]+=1;d["correct"]+=ok;d["ties"]+=q["pick"] is None
        d["gold_nll"]+=-math.log(max(p[y],1e-15))
        d["gold_brier"]+=math.fsum((e-float(j==y))**2 for j,e in enumerate(p))
        d["teacher_ce"]+=-math.fsum(float(e)*math.log(max(v,1e-15)) for e,v in zip(t,p))
        d["teacher_brier"]+=math.fsum((e-float(v))**2 for e,v in zip(p,t))
        paired[k][r["group"]]=ok
        by_cluster[k][r["cluster"]].append(ok);by_k[k][len(p)].append(ok)
        for threshold in (.5,.7,.9):
            if q["pick"] is not None and max(p)>=threshold:confidence[k][str(threshold)].append(ok)
    metrics={}
    for k,d in sums.items():
        n=d["count"]
        metrics[k]={"count":int(n),"correct":int(d["correct"]),"ties":int(d["ties"]),"accuracy":d["correct"]/n,
                    **{m:d[m]/n for m in ("gold_nll","gold_brier","teacher_ce","teacher_brier")},
                    "by_cluster":{c:{"n":len(v),"correct":sum(v)} for c,v in by_cluster[k].items()},
                    "by_candidate_count":{str(c):{"n":len(v),"correct":sum(v)} for c,v in by_k[k].items()},
                    "selective":{str(t):{"covered":len(confidence[k][str(t)]),"wrong":len(confidence[k][str(t)])-sum(confidence[k][str(t)])} for t in (.5,.7,.9)}}
    inc,chal=model["incumbent"],model["challenger"]
    groups=sorted(paired[inc])
    delta=np.array([paired[chal][g]-paired[inc][g] for g in groups],dtype=float)
    rng=np.random.default_rng(502)
    boot=delta[rng.integers(len(delta),size=(10000,len(delta)))].mean(1)
    lo,hi=np.quantile(boot,[.025,.975])
    ii,cc=metrics[inc],metrics[chal]
    timing=model["timing"];base=timing[inc]["cpu_seconds"]/max(ii["correct"],1)
    candidate=timing[chal]["cpu_seconds"]/max(cc["correct"],1)
    gates={
        "independent_groups":len(rs)>=128 and len(set(r["cluster"] for r in rs.values()))>=4,
        "receipts_and_corruptions":mutations==4*len(pred),
        "proxy_accuracy_gain":float(delta.mean())>=.03 and float(lo)>0,
        "gold_nll_noninferiority":cc["gold_nll"]<=ii["gold_nll"]+.02,
        "scorer_cost":timing[chal]["p95_ms"]<=5 and candidate<=2*base,
    }
    return {"incumbent":inc,"challenger":chal,"groups":len(rs),"metrics":metrics,
            "uniform_expected_accuracy":sum(1/len(r["candidates"]) for r in rs.values())/len(rs),
            "position_first_accuracy":sum(labs[rid][0]==0 for rid in rs)/len(rs),
            "teacher_gold_agreement":sum(labs[rid][0]==int(np.argmax(labs[rid][1])) for rid in rs)/len(rs),
            "gain":float(delta.mean()),"gain_ci95":[float(lo),float(hi)],
            "scorer_cpu_per_proxy_correct_ratio":candidate/base if base else None,
            "receipts":len(pred),"mutations_rejected":mutations,"gates":gates,
            "cluster_sensitivity":{c:(sum(paired[chal][r["group"]]-paired[inc][r["group"]] for r in rs.values() if r["cluster"]!=c)/sum(r["cluster"]!=c for r in rs.values())) for c in sorted({r["cluster"] for r in rs.values()})}}


if __name__=="__main__":
    p=argparse.ArgumentParser()
    for key in ("selection","features","source","run"):p.add_argument(key,type=Path)
    a=p.parse_args()
    records=json.loads(gzip.decompress(a.features.read_bytes()))
    raw=gzip.decompress((a.run/"predictions.json.gz").read_bytes())
    sha=hashlib.sha256(raw).hexdigest()
    if sha!=(a.run/"prediction.sha256").read_text().strip():raise ValueError("predictions not frozen")
    pred=json.loads(raw);model=json.loads((a.run/"model.json").read_text())
    # Open test labels only after committed prediction hash and fit receipt.
    labs=label_records(json.loads(a.selection.read_text()),records,a.source,{"shifted"})
    result=score(records,labs,model,pred)
    if hashlib.sha256(gzip.decompress((a.run/"predictions.json.gz").read_bytes())).hexdigest()!=sha:raise ValueError("predictions changed")
    (a.run/"summary.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("metrics","cluster_sensitivity")},indent=2))
