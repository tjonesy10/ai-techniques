"""Separate verifier, exhaustive reference, paired budgeted search."""
import argparse
from datetime import datetime, timezone
import hashlib
from itertools import combinations
import json
import platform
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.composition import Scorer, search
from fixtures import instance, SEEDS, BUDGET

def judge(task, ids):
    if not isinstance(ids,list) or any(type(i) is not int or i<0 or i>=len(task["components"]) for i in ids):
        return None
    selected=set(ids)
    if len(selected)!=len(ids):
        return None
    if any(set(pair).issubset(selected) for pair in task["conflicts"]):
        return None
    cost=sum(task["components"][i]["cost"] for i in ids)
    if cost>task["budget"]:
        return None
    covered=set()
    for i in ids:
        covered.update(task["components"][i]["covers"])
    return sum(task["weights"][j] for j in covered),-cost

def controls():
    task={"components":[{"cost":2,"covers":[0]},{"cost":2,"covers":[0,1]},{"cost":6,"covers":[1]},{"cost":1,"covers":[1]}],
          "weights":[3,5],"budget":5,"conflicts":[[0,3]]}
    bad={"duplicate":[0,0],"bool":[True],"unknown":[4],"over_budget":[2],"incompatible":[0,3],"malformed":{"ids":[0]}}
    result={name:judge(task,x) is None for name,x in bad.items()}
    if judge(task,[0,1])!=(8,-4) or judge(task,[])!=(0,0) or not all(result.values()):
        raise RuntimeError("judge control failed")
    return result

def exact(task):
    n=len(task["components"])
    best=None
    best_ids=None
    scorer=Scorer(task,1)
    for k in range(n+1):
        for seq in combinations(range(n),k):
            ids=list(seq)
            score=judge(task,ids)
            mask=sum(1<<i for i in ids)
            if score!=scorer.raw(mask):
                raise RuntimeError("internal scorer disagrees with independent verifier")
            if score is not None and (best is None or score>best):
                best,best_ids=score,ids
    return best,best_ids

def now():
    return datetime.now(timezone.utc).isoformat()

def evaluate():
    start=now()
    checks=controls()
    modes=("greedy","random","multistart","repair")
    rows=[]
    for seed in SEEDS:
        task=instance(seed)
        optimum,ids=exact(task)
        row={"seed":seed,"optimum":list(optimum),"optimum_ids":ids,"task":task}
        for mode in modes:
            result=search(task,mode,BUDGET)
            verified=judge(task,result["ids"])
            if verified is None or tuple(result["score"])!=verified or verified>optimum or result["attempts"]>BUDGET:
                raise RuntimeError("invalid final candidate")
            if mode!="greedy" and result["attempts"]!=BUDGET:
                raise RuntimeError("unequal scoring budget")
            result["coverage_regret"]=optimum[0]-verified[0]
            result["optimal"]=verified==optimum
            result["cost_regret_at_full_coverage"]=optimum[1]-verified[1] if optimum[0]==verified[0] else None
            row[mode]=result
        rows.append(row)
    metrics={}
    for mode in modes:
        results=[r[mode] for r in rows]
        metrics[mode]={k:sum(x[k] for x in results) for k in ("coverage_regret","optimal","attempts","invalid","unique")}
        metrics[mode]["verified"]=len(results)
        metrics[mode]["cost_regret_at_full_coverage"]=sum(x["cost_regret_at_full_coverage"] or 0 for x in results)
        metrics[mode]["full_coverage_count"]=sum(x["cost_regret_at_full_coverage"] is not None for x in results)
    paired={}
    for mode in modes:
        for other in modes:
            if mode==other: continue
            diffs=[(r[mode]["score"]>r[other]["score"])-(r[mode]["score"]<r[other]["score"]) for r in rows]
            paired[mode+" vs "+other]={"wins":diffs.count(1),"ties":diffs.count(0),"losses":diffs.count(-1)}
    paths=["benchmarks/composition/fixtures.py","benchmarks/composition/evaluate.py","src/composition.py"]
    return dict(started_at=start,completed_at=now(),split="development",environment={"python":platform.python_version(),"platform":platform.platform()},
                hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},
                seeds=list(SEEDS),budget=BUDGET,oracle_subsets=len(SEEDS)*4096,judge_controls=checks,
                metrics=metrics,paired=paired,cases=rows,wall_power_w=None,total_energy_j=None)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=evaluate()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,separators=(",",":"))+"\n")
    print(json.dumps({k:report[k] for k in ("metrics","paired","judge_controls")},indent=2))
