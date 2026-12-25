"""Independent verifier for X43; arithmetic logic uses the checked X42 AST parser."""
import argparse,collections,copy,importlib.util,json,math,time
from pathlib import Path
from cases import EXPRESSIONS,CASES
spec=importlib.util.spec_from_file_location("x42_verify",Path(__file__).resolve().parents[1]/"arloop_arithmetic"/"verify.py")
v=importlib.util.module_from_spec(spec);spec.loader.exec_module(v)
MODELS=v.MODELS
def verify(rows):
    expected={}
    for (cid,expr,gold),(cid2,bare,few,gold2) in zip(EXPRESSIONS,CASES):
        assert cid==cid2 and v.exact(expr)==gold==gold2
        for model in MODELS:
            for render,text in (("raw",bare),("structured",few)):
                for depth in (1,2,3):expected[(model,cid,render,depth)]=(text,gold)
    got={}
    for r in rows:
        k=(r["model"],r["id"],r["render"],r["depth"])
        assert k in expected and k not in got
        txt,gold=expected[k];assert (r["prompt"],r["gold"])==(txt,gold)
        p=r["probs"];assert len(p)==10 and all(math.isfinite(x) and 0<=x<=1 for x in p) and abs(sum(p)-1)<1e-5
        assert r["prediction"]==max(range(10),key=p.__getitem__)
        assert r["seconds"]>=0 and math.isfinite(r["seconds"]) and r["tokens"]>0
        got[k]=r
    assert set(got)==set(expected)
    stats={"cases":len(CASES),"calls":len(rows),"exact_baseline_correct":len(CASES),
           "majority_baseline_correct":max(collections.Counter(g for _,_,g in EXPRESSIONS).values()),"arms":{}}
    for model in MODELS:
        for render in ("raw","structured"):
            for depth in (1,2,3):
                rr=[r for r in rows if (r["model"],r["render"],r["depth"])==(model,render,depth)]
                correct=sum(r["prediction"]==r["gold"] for r in rr);elapsed=sum(r["seconds"] for r in rr)
                stats["arms"][f"{model}/{render}/{depth}"]={"correct":correct,"total":len(rr),"seconds":elapsed,
                    "seconds_per_correct":elapsed/correct if correct else None,
                    "tokens":sum(r["tokens"] for r in rr),"global_digit_correct":sum(r["global_top_text"]==str(r["gold"]) for r in rr),
                    "predicted_counts":dict(collections.Counter(r["prediction"] for r in rr))}
    return stats
def main():
    p=argparse.ArgumentParser();p.add_argument("run",type=Path);a=p.parse_args()
    rows=[json.loads(l) for m in MODELS for l in (a.run/(m+".jsonl")).read_text().splitlines()]
    stats=verify(rows);n=0
    for field,value in [("gold",-1),("prediction",-1),("prompt","wrong"),("probs",[1]*10)]:
        bad=copy.deepcopy(rows);bad[0][field]=value
        try:verify(bad)
        except AssertionError:n+=1
        else:raise AssertionError(field)
    try:verify(rows[:-1])
    except AssertionError:n+=1
    else:raise AssertionError("missing log")
    stats["corruptions_rejected"]=n;print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
