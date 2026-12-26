"""Independent review-budget and calibration audit against source labels."""
import argparse,copy,hashlib,json,math
from pathlib import Path
from tools.x292_mutation_pins import TRAIN,TEST as T2
from tools.x291_slot import FILES as T1
from tools.x293_mutation_model import TEST as T3
from tools.x294_mutation_gate import TEST
from tools.x292_mutation_audit import reference
from tools.x293_mutation_model_audit import get_raw
P=("confidence","novel","supported","correct")
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def previous(r,raw,key):
    i=int(key.rsplit("|",1)[1]);s=r["service"];turns=raw[r["dialogue"]]["turns"]
    for t in reversed(turns[:i]):
        if t["speaker"]!="USER":continue
        v=[x["state"]["slot_values"] for x in t["frames"] if x["service"]==s]
        if v:return v[-1]
    return {}

def check(row,r,raw):
    assert (row["stratum"],row["gold"],row["service"],row["file"])==(r["typ"],r["label"],r["service"],r["file"])
    pred=row["pred"];scores=row["scores"];assert set(scores)==set(P)
    if pred is None:
        assert row["span_sha256"] is None and row["same_value"] is False and all(s is None for s in scores.values());return
    k,a,b=pred;assert k in r["fields"] and (a,b) in r["spans"]
    span=r["target"][a:b];assert h(span)==row["span_sha256"]
    prior=previous(r,raw,row["key"])
    same=any(v.casefold()==span.casefold() for v in prior.get(k,[]))
    assert same==row["same_value"]
    assert scores["novel"]==(None if same else scores["confidence"])
    assert all(math.isfinite(scores[p]) for p in ("confidence","supported","correct"))
def verify_set(rows,ref,raw):
    assert len(rows)==len(ref)==len({r["key"] for r in rows})
    assert {r["key"] for r in rows}==set(ref)
    for r in rows:check(r,ref[r["key"]],raw)
def threshold(rows,p):
    ranked=sorted((r for r in rows if r["scores"][p] is not None),key=lambda r:-r["scores"][p])
    n=c=0;valid=[]
    for i,r in enumerate(ranked):
        n+=1;c+=r["pred"] is not None and r["pred"]==r["gold"];s=r["scores"][p]
        if i==len(ranked)-1 or ranked[i+1]["scores"][p]!=s:
            if n>=20 and c/n>=.95:valid.append(s)
    return min(valid) if valid else None
def score(rows,p,th):
    selected={r["key"] for r in rows if th is not None and r["scores"][p] is not None and r["scores"][p]>=th}
    true={r["key"] for r in rows if r["pred"] is not None and r["pred"]==r["gold"]}
    supp=sum(r["gold"] is not None for r in rows);c=len(selected&true);n=len(selected)
    return dict(total=len(rows),supported=supp,raw_exact=len(true),releases=n,correct=c,wrong=n-c,precision=c/n if n else None,recall=c/supp if supp else None)
def review(rows,p):
    # Partition into scored and unavailable then order independently.
    tie=lambda r:h("x294-review:"+r["key"])
    if p=="hash":ranks=sorted(rows,key=tie)
    else:ranks=sorted((r for r in rows if r["scores"][p] is not None),key=lambda r:(-r["scores"][p],tie(r)))+sorted((r for r in rows if r["scores"][p] is None),key=tie)
    n=len(rows)//10;chosen=ranks[:n];supp=sum(r["gold"] is not None for r in rows)
    correct=sum(r["pred"] is not None and r["pred"]==r["gold"] for r in chosen);unavailable=sum(r["pred"] is None for r in chosen)
    return dict(budget=n,correct=correct,wrong_proposal=n-correct-unavailable,unavailable=unavailable,precision=correct/n if n else None,recall=correct/supp if supp else None,order_sha256=h("|".join(r["key"] for r in chosen)))

def audit(train,test,prev,out):
    ref=reference(train,TRAIN,False)|reference(test,TEST,True)
    rt=get_raw(train,TRAIN);re=get_raw(test,TEST)
    assert not set(rt)&set(re)
    for base,pins in zip(prev,(T1,T2,T3)):assert not set(re)&set(get_raw(base,pins))
    sets={s:[json.loads(l) for l in (out/(s+".jsonl")).read_text().splitlines()] for s in ("cal","test")}
    for s,raw in (("cal",rt),("test",re)):verify_set(sets[s],ref[s],raw)
    report=json.loads((out/"report.json").read_text())
    counts={s:len(rs) for s,rs in ref.items()}
    for s,n in counts.items():assert n==report[s+"_count"]
    for fold in report["folds"]:
        i=fold["fold"];valid=[r for r in ref["train"].values() if int(h("x294-oof:"+r["dialogue"]),16)%4==i]
        assert len(valid)==fold["valid"] and len(ref["train"])-len(valid)==fold["train"] and len({r["dialogue"] for r in valid})==fold["valid_dialogues"]
        assert sum(r["label"] is not None for r in valid)==fold["supported"] and fold["positive"]<=fold["supported"]
        assert len(fold["model_sha256"])==len(fold["receipt_sha256"])==64
    assert sum(x["valid"] for x in report["folds"])==counts["train"]
    thresholds={p:threshold(sets["cal"],p) for p in P}
    assert thresholds==report["thresholds"]==json.loads((out/"thresholds.json").read_text())
    metrics={s:{p:score(rows,p,thresholds[p]) for p in P} for s,rows in sets.items()};assert metrics==report["metrics"]
    seen={r["service"] for r in ref["train"].values()};assert sorted(seen)==report["training_services"]
    bs={s:{p:score([r for r in sets["test"] if (r["service"] in seen)==(s=="seen")],p,thresholds[p]) for p in P} for s in ("seen","unseen")}
    assert bs==report["by_seen"]
    services={s:{p:score([r for r in sets["test"] if r["service"]==s],p,thresholds[p]) for p in P} for s in sorted({r["service"] for r in sets["test"]})}
    assert services==report["by_service"]
    review_metrics={p:review(sets["test"],p) for p in (*P,"hash")};assert review_metrics==report["review"]
    t=metrics["test"];c=t["correct"];baseline=max([t[p]["recall"] or 0 for p in P[:-1] if (t[p]["precision"] or 0)>=.95]+[0])
    gates=dict(precision=(c["precision"] or 0)>=.95,releases=c["releases"]>=20,recall=(c["recall"] or 0)>=.25,gain=(c["recall"] or 0)>=baseline+.05)
    review_gate=(review_metrics["correct"]["precision"] or 0)>=max(review_metrics[p]["precision"] or 0 for p in (*P[:-1],"hash"))+.10
    row=next(r for r in sets["test"] if r["gold"] is not None and r["pred"] is not None);controls=0
    for defect in ("gold","bounds","hash","same","score"):
        alt=copy.deepcopy(row)
        if defect=="gold":alt["gold"]=None
        elif defect=="bounds":alt["pred"][1]=-1
        elif defect=="hash":alt["span_sha256"]="0"
        elif defect=="same":alt["same_value"]=not alt["same_value"]
        else:alt["scores"]["correct"]=float("inf")
        try:check(alt,ref["test"][row["key"]],re)
        except AssertionError:controls+=1
        else:raise AssertionError(defect)
    try:verify_set(sets["test"][:-1],ref["test"],re)
    except AssertionError:controls+=1
    else:raise AssertionError("missing row")
    assert thresholds|{"correct":999999}!=thresholds;controls+=1
    result=dict(verified_rows=sum(len(rows) for rows in sets.values()),controls=controls,autonomy_gates=gates,autonomy_gate=all(gates.values()),review_gate=review_gate,report=report)
    (out/"audit.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n");print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--train",type=Path,required=True);p.add_argument("--test",type=Path,required=True);p.add_argument("--previous",type=Path,nargs=3,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();audit(a.train,a.test,a.previous,a.output)
