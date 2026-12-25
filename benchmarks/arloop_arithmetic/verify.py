"""Verify independently parsed expressions and complete, consistent receipts."""
import argparse,ast,copy,json,math,operator
from pathlib import Path
from cases import CASES,prompt
OPS={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul}
def exact(expr):
    def rec(n):
        if isinstance(n,ast.Constant) and type(n.value) is int:return n.value
        if isinstance(n,ast.BinOp) and type(n.op) in OPS:return OPS[type(n.op)](rec(n.left),rec(n.right))
        raise ValueError("unsupported expression")
    return rec(ast.parse(expr,mode="eval").body)
MODELS=("ARLoop-0.6B","PreNormLoop-0.6B")
def verify(rows):
    expected={}
    for cid,raw,struct,gold in CASES:
        assert exact(raw)==exact(struct)==gold and 0<=gold<=9
        # The renderings must parse to identical binary operator trees.
        assert ast.dump(ast.parse(raw,mode="eval"))==ast.dump(ast.parse(struct,mode="eval"))
        for model in MODELS:
            for render,expr in (("raw",raw),("structured",struct)):
                for depth in (1,2,3):expected[(model,cid,render,depth)]=(expr,gold)
    got={}
    for r in rows:
        k=(r["model"],r["id"],r["render"],r["depth"])
        assert k in expected and k not in got
        expr,gold=expected[k];assert r["prompt"]==prompt(expr) and r["gold"]==gold
        probs=r["probs"];assert len(probs)==10 and all(math.isfinite(x) and 0<=x<=1 for x in probs) and abs(sum(probs)-1)<1e-5
        assert r["prediction"]==max(range(10),key=probs.__getitem__)
        assert r["seconds"]>=0 and math.isfinite(r["seconds"]) and r["tokens"]>0
        got[k]=r
    assert set(got)==set(expected)
    stats={"cases":len(CASES),"calls":len(rows),"exact_baseline_correct":len(CASES),"arms":{}}
    for model in MODELS:
        for render in ("raw","structured"):
            for depth in (1,2,3):
                rr=[r for r in rows if (r["model"],r["render"],r["depth"])==(model,render,depth)]
                correct=sum(r["gold"]==r["prediction"] for r in rr)
                elapsed=sum(r["seconds"] for r in rr)
                stats["arms"][f"{model}/{render}/{depth}"]={"correct":correct,"total":len(rr),"seconds":elapsed,
                    "seconds_per_correct":elapsed/correct if correct else None,
                    "tokens":sum(r["tokens"] for r in rr),
                    "global_digit_correct":sum(r["global_top_text"]==str(r["gold"]) for r in rr),
                    "by_family":{k:sum(r["gold"]==r["prediction"] for r in rr if r["id"].startswith(k)) for k in ("s","m","d")}}
    stats["paired"]={}
    for model in MODELS:
        for render in ("raw","structured"):
            one=[got[(model,c[0],render,1)] for c in CASES];three=[got[(model,c[0],render,3)] for c in CASES]
            stats["paired"][f"{model}/{render}/1_to_3"]={"improved":sum(a["prediction"]!=a["gold"] and b["prediction"]==b["gold"] for a,b in zip(one,three)),
                "regressed":sum(a["prediction"]==a["gold"] and b["prediction"]!=b["gold"] for a,b in zip(one,three))}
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
    stats["corruptions_rejected"]=n
    print(json.dumps(stats,indent=2))
if __name__=="__main__":main()
