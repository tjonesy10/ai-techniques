"""Independent persisted result recount and feasibility check (reruns oracle)."""
import json,sys
from pathlib import Path
from evaluate import instance,judge,oracle
def verify(path):
    r=json.loads((path/"report.json").read_text())
    rows=[json.loads(l) for n in r["case_files"] for l in (path/n).read_text().splitlines()]
    assert len(rows)==48 and {x["seed"] for x in rows}==set(range(100,124))|set(range(200,224))
    modes=("greedy","repair","union_exact","fractional_exact","fractional_gap2")
    for x in rows:
        t=instance(x["seed"]);opt=oracle(t)[0,0]
        assert list(opt)==x["optimum"]
        for m in modes:
            a=x[m];assert judge(t,a["ids"])==tuple(a["score"])<=opt
            if "upper" in a:assert opt<=tuple(a["upper"])
            if m.endswith("_exact"):assert tuple(a["score"])==opt and a["reason"]=="exact"
            if m=="fractional_gap2":assert a["expanded_nodes"]<=160 and (a["reason"]=="budget" or a["upper"][0]-a["score"][0]<=2)
    for cohort in ("all","prior","new"):
        subset=[x for x in rows if cohort=="all" or x["cohort"]==cohort]
        for m in modes:
            q=r["metrics"][cohort][m];rr=[x[m] for x in subset]
            assert q["optimal"]==sum(x[m]["score"]==x["optimum"] for x in subset)
            assert q["coverage_regret"]==sum(x["optimum"][0]-x[m]["score"][0] for x in subset)
            assert q["cost_regret_when_coverage_equal"]==sum(x["optimum"][1]-x[m]["score"][1] for x in subset if x["optimum"][0]==x[m]["score"][0])
            for k in ("attempts","expanded_nodes","bound_evaluations","candidate_scores","greedy_calls"):
                if k in q:assert q[k]==sum(x[k] for x in rr)
    assert all(r["controls"].values())
    return {"cases":48,"both_exact":48,"verified_results":240,"oracle_subsets":r["oracle_subsets"]}
if __name__=="__main__":print(json.dumps(verify(Path(sys.argv[1]))))
