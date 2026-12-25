"""Audit candidate upper bounds against exhaustive independent prefix optima."""
import argparse,copy,hashlib,json,sys,time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from benchmarks.composition.fixtures import instance
from src.composition import search
from src.adaptive_search import solve

def judge(task,ids):
    if not isinstance(ids,list) or any(type(i) is not int or i<0 or i>=len(task["components"]) for i in ids) or len(set(ids))!=len(ids):return None
    selected=set(ids)
    if any(set(pair)<=selected for pair in task["conflicts"]):return None
    cost=sum(task["components"][i]["cost"] for i in ids)
    if cost>task["budget"]:return None
    covered={j for i in ids for j in task["components"][i]["covers"]}
    return sum(task["weights"][j] for j in covered),-cost

def oracle(task):
    n=len(task["components"]);prefix={}
    for mask in range(1<<n):
        ids=[i for i in range(n) if mask>>i&1]
        score=judge(task,ids)
        if score is None:continue
        for k in range(n+1):
            key=(k,mask&((1<<k)-1))
            if key not in prefix or score>prefix[key]:prefix[key]=score
    return prefix
def verify(task,result,prefix,tolerance):
    score=judge(task,result["ids"])
    if score is None or score!=tuple(result["score"]):return False
    best=prefix[0,0];upper=tuple(result["upper"])
    if not score<=best<=upper:return False
    if result["reason"]=="exact" and (score!=upper or score!=best):return False
    if result["reason"]=="coverage_gap" and (tolerance is None or upper[0]-score[0]>tolerance):return False
    if result["reason"] not in ("exact","coverage_gap","budget"):return False
    return all(tuple(ub)>=prefix[k,mask] for k,mask,ub in result["audit"])

def now():return datetime.now(timezone.utc).isoformat()
def evaluate():
    start=now();rows=[];controls={}
    for seed in list(range(100,124))+list(range(200,224)):
        task=instance(seed);tic=time.perf_counter();prefix=oracle(task);oracle_secs=time.perf_counter()-tic
        optimum=prefix[0,0]
        row={"seed":seed,"cohort":"prior" if seed<200 else "new","optimum":list(optimum),"oracle_seconds":oracle_secs}
        for key in ("greedy","repair"):
            tic=time.perf_counter();a=search(task,key,160);a["seconds"]=time.perf_counter()-tic
            assert judge(task,a["ids"])==tuple(a["score"])<=optimum
            row[key]=a
        for name,bound,cap,gap in (("union_exact","union",8191,None),("fractional_exact","fractional",8191,None),("fractional_gap2","fractional",160,2)):
            tic=time.perf_counter();a=solve(task,bound,cap,gap);a["seconds"]=time.perf_counter()-tic
            assert verify(task,a,prefix,gap),(seed,name,a)
            assert a["expanded_nodes"]<=cap
            if gap is None:assert a["reason"]=="exact" and tuple(a["score"])==optimum
            if not controls:
                bad=copy.deepcopy(a);bad["audit"][0]=(0,0,(-1,0));controls["tampered_upper"]=not verify(task,bad,prefix,gap)
                bad=copy.deepcopy(a);bad["ids"]=[len(task["components"])];controls["infeasible"]=not verify(task,bad,prefix,gap)
                bad=copy.deepcopy(a);bad["ids"]=[];bad["score"]=[0,0];bad["reason"]="exact";controls["false_optimum"]=not verify(task,bad,prefix,gap)
                bad=copy.deepcopy(a);bad["reason"]="coverage_gap";bad["upper"]=[a["score"][0]+3,0];controls["false_gap"]=not verify(task,bad,prefix,2)
            del a["audit"];row[name]=a
        rows.append(row)
    assert all(controls.values())
    modes=("greedy","repair","union_exact","fractional_exact","fractional_gap2")
    metrics={}
    for cohort in ("all","prior","new"):
        subset=[r for r in rows if cohort=="all" or r["cohort"]==cohort];metrics[cohort]={}
        for mode in modes:
            rr=[r[mode] for r in subset]
            m={"n":len(rr),"optimal":sum(r[mode]["score"]==r["optimum"] for r in subset),
               "coverage_regret":sum(r["optimum"][0]-r[mode]["score"][0] for r in subset),
               "cost_regret_when_coverage_equal":sum(r["optimum"][1]-r[mode]["score"][1] for r in subset if r["optimum"][0]==r[mode]["score"][0]),
               "seconds":sum(x["seconds"] for x in rr)}
            for k in ("attempts","expanded_nodes","bound_evaluations","candidate_scores","greedy_calls"):
                if k in rr[0]:m[k]=sum(x[k] for x in rr)
            if "reason" in rr[0]:
                m["reasons"]={reason:sum(x["reason"]==reason for x in rr) for reason in ("exact","coverage_gap","budget")}
                m["max_certified_coverage_gap"]=max(x["upper"][0]-x["score"][0] for x in rr)
                m["no_expansion"]=sum(x["expanded_nodes"]==0 for x in rr)
            metrics[cohort][mode]=m
    return {"started_at":start,"completed_at":now(),"metrics":metrics,"controls":controls,"rows":rows,"oracle_subsets":48*4096,
            "wall_power_w":None,"hashes":{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (
                "src/adaptive_search.py","src/composition.py","benchmarks/composition/fixtures.py","benchmarks/adaptive_search/evaluate.py")}}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args();r=evaluate()
    a.out.mkdir(parents=True,exist_ok=True);rows=r.pop("rows");r["case_files"]=[]
    for i in range(0,len(rows),12):
        path=a.out/f"cases-{i//12:02d}.jsonl";path.write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in rows[i:i+12]));r["case_files"].append(path.name)
    (a.out/"report.json").write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps({"metrics":r["metrics"]["all"],"controls":r["controls"]},indent=2))
