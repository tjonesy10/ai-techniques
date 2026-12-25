"""Separate finite oracle; verify traces and reject fabricated witness/counts."""
import argparse,copy,itertools,json,math
from pathlib import Path
def audit(rows,fixtures):
    tasks={x["id"]:x for x in fixtures};assert len(rows)==len(tasks) and {x["case"] for x in rows}==set(tasks)
    totals={};allv=list(itertools.product(range(10),repeat=4))
    for r in rows:
        case=tasks[r["case"]];assert r["group"]==case["group"]
        solutions=set(v for v in allv if all(row[0]*v[0]+row[1]*v[1]+row[2]*v[2]+row[3]*v[3]==row[4] for row in case["linear"]))
        assert r["solution_count"]==len(solutions);assert (len(solutions)==1 if case["group"]=="unique" else len(solutions)==0 if case["group"]=="none" else len(solutions)>1)
        scores=r["scores"];assert len(scores)==4 and all(len(s)==10 and all(math.isfinite(x) for x in s) for s in scores)
        rank=[sorted(range(10),key=lambda d:(-score[d],d)) for score in scores];raw=tuple(x[0] for x in rank);assert r["raw_candidate"]==list(raw)
        pool=list(itertools.product(*(x[:2] for x in rank)));pool.sort(key=lambda v:(-sum(scores[i][d] for i,d in enumerate(v)),v));ordered=pool+[v for v in allv if v not in set(pool)]
        for name,order in (("brute",allv),("checked_proposal",[raw]),("hybrid",ordered)):
            hits=[i for i,v in enumerate(order) if v in solutions];first=hits[0] if hits else None
            expect=list(order[first]) if first is not None else None;n=first+1 if first is not None else len(order)
            assert r[name]["witness"]==expect and r[name]["checks"]==n and math.isfinite(r[name]["seconds"]) and r[name]["seconds"]>=0
        for key in ("model_seconds","rank_setup_seconds","certificate_seconds"):assert math.isfinite(r[key]) and r[key]>=0
        for group in (case["group"],"all"):
            st=totals.setdefault(group,dict(cases=0,solvable=0,unique=0,raw_valid=0,raw_invalid=0,brute_found=0,hybrid_found=0,brute_checks=0,hybrid_checks=0,brute_seconds=0.,hybrid_seconds=0.,model_seconds=0.,certificate_seconds=0.))
            st["cases"]+=1;st["solvable"]+=bool(solutions);st["unique"]+=len(solutions)==1;st["raw_valid"]+=raw in solutions;st["raw_invalid"]+=raw not in solutions
            st["brute_found"]+=r["brute"]["witness"] is not None;st["hybrid_found"]+=r["hybrid"]["witness"] is not None
            st["brute_checks"]+=r["brute"]["checks"];st["hybrid_checks"]+=r["hybrid"]["checks"];st["brute_seconds"]+=r["brute"]["seconds"];st["hybrid_seconds"]+=r["hybrid"]["seconds"]+r["model_seconds"]+r["rank_setup_seconds"];st["model_seconds"]+=r["model_seconds"];st["certificate_seconds"]+=r["certificate_seconds"]
    return dict(cases=len(rows),oracle_assignments=len(rows)*10000,groups=totals)
def main():
    p=argparse.ArgumentParser();p.add_argument("receipts");p.add_argument("fixtures");a=p.parse_args();rows=[json.loads(x) for x in Path(a.receipts).read_text().splitlines()];fixtures=json.loads(Path(a.fixtures).read_text());m=audit(rows,fixtures)
    rejected=0
    for t in ("missing","raw","count","witness","checks"):
        b=copy.deepcopy(rows)
        if t=="missing":b.pop()
        elif t=="raw":b[0]["raw_candidate"]=[99]*4
        elif t=="count":b[0]["solution_count"]+=1
        elif t=="witness":b[0]["hybrid"]["witness"]=[99]*4
        else:b[0]["brute"]["checks"]+=1
        try:audit(b,fixtures)
        except AssertionError:rejected+=1
        else:raise AssertionError(t)
    m["corruptions_rejected"]=rejected;print(json.dumps(m,indent=2))
if __name__=="__main__":main()
