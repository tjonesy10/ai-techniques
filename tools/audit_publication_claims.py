"""Adversarial review of proposed lab publication code (PR2 snapshot).

Run against a checkout containing tools/evidence.py and tools/build_frontier.py:
  python tools/audit_publication_claims.py --repo /path/to/pr2
No model inference, no external source downloads. Audits communication of evidence,
not the underlying experiments.
"""
import argparse, copy, json, math, statistics, sys
from pathlib import Path

def rows(path):
    return [json.loads(x) for x in path.read_text().splitlines() if x.strip()]

def audit(root):
    sys.path.insert(0,str(root.resolve()))
    from tools.evidence import grade_finding, has_independent_verification, has_uncertainty_interval
    from tools.build_frontier import dominates, mark_frontier
    exp={"status":"heldout_completed"}
    verified={"status":"completed","split":"externally_authored_fixed_test","verification":"independently recounted","seeds":[42],"uncertainty":"one split"}
    def grade_case(name,e,r,expected,rep=None):
        actual=grade_finding(e,r,rep)
        return dict(name=name,actual=actual,expected=expected,passed=actual==expected)
    grade_cases=[
      grade_case("positive_single_verified",exp,verified,"B"),
      grade_case("positive_replicated_multiseed",exp,{**verified,"seeds":[1,2,3]},"A",{"verdict":"replicated"}),
      grade_case("failed_replication",exp,verified,"F",{"verdict":"failed"}),
      grade_case("negative_verification",exp,{**verified,"verification":"No independent verification was performed; only author report."},"D"),
      grade_case("negative_interval",exp,{**verified,"uncertainty":"No confidence interval was computed."},"B"),
      grade_case("duplicate_seeds",exp,{**verified,"seeds":[42,42,42]},"B"),
      grade_case("negative_holdout",{"status":"development_completed"},{**verified,"split":"not heldout; training rows"},"C"),
      grade_case("threshold_deviation",exp,{**verified,"seeds":[1,2,3],"deviations":"threshold changed after seeing test outcomes"},"C",{"verdict":"replicated"}),
      grade_case("deterministic_recount_without_interval_or_seeds",exp,{**verified,"seeds":[]},"B",{"verdict":"replicated"}),
      grade_case("partial_replication",exp,{**verified,"seeds":[1,2,3]},"B",{"verdict":"partially"}),
    ]
    base={"id":"a","family":"demo","quality_value":.9,"quality_metric":"accuracy","quality_direction":"higher","cost_value":1.,"cost_kind":"measured","cost_metric":"elapsed","cost_unit":"seconds","boundary":"same toy test"}
    worse={**base,"id":"b","quality_value":.8,"cost_value":2.}
    def frontier_case(name,a,b,expected):
        actual=dominates(a,b)
        return dict(name=name,actual=actual,expected=expected,passed=actual==expected)
    front_cases=[
      frontier_case("positive_same_axes",base,worse,True),
      frontier_case("different_cost_units",base,{**worse,"cost_unit":"joules"},False),
      frontier_case("different_quality_metric",base,{**worse,"quality_metric":"coverage"},False),
      frontier_case("different_workload_family",base,{**worse,"family":"other"},False),
      frontier_case("different_cost_boundary",base,{**worse,"cost_metric":"setup_plus_elapsed"},False),
      frontier_case("different_cost_kind",base,{**worse,"cost_kind":"estimated"},False),
      frontier_case("negative_unknown_null",base,{**worse,"cost_value":None,"cost_kind":"unknown"},False)
    ]
    unknown={**base,"cost_kind":"unknown","cost_value":1.0}
    actual=mark_frontier([unknown])[0]["on_frontier"]
    front_cases.append(dict(name="unknown_numeric_should_not_be_frontier",actual=actual,expected=False,passed=actual is False))
    ex=rows(root/"data/experiments.jsonl"); runs={r["id"]:r for r in rows(root/"data/runs.jsonl")}
    reps={r["original_experiment_id"]:r for r in rows(root/"data/replications.jsonl")}
    allgrades={}; a_details=[]
    for e in ex:
        latest=None
        for rid in e.get("run_ids",[]):
            r=runs.get(rid)
            if r and r.get("status")!="aborted": latest=r
        grade=grade_finding(e,latest,reps.get(e["id"]))
        allgrades[e["id"]]=grade
        if grade=="A":
            a_details.append(dict(experiment=e["id"],run=latest["id"],seeds=latest.get("seeds",[]),uncertainty=latest.get("uncertainty"),replication=(reps.get(e["id"]) or {}).get("verdict"),has_interval=has_uncertainty_interval(latest)))
    # Recount all point numbers from original run fields; not rerunning inference.
    cl=runs["RUN-X18-heldout-001"]["models"]; ag=runs["RUN-X53-heldout-001"]["metrics"]; wi=runs["RUN-X61-heldout-001"]["metrics"]; maze=runs["RUN-X67-heldout-001"]["metrics"]["maps"][0]; logic=runs["RUN-X31-heldout-001"]["metrics"]["hard"]; quant=runs["RUN-X79-heldout-001"]["metrics"]; spec=runs["RUN-X78-heldout-001"]["metrics"]
    agg=ag["primary"]["mixes"]["clean"]["policies"]; sec=ag["secondary"]["mixes"]["clean"]["policies"]
    expected={
      "FP-X18-word":(cl["word"]["score"]["known_coverage"],cl["word"]["inference_seconds"]),
      "FP-X18-wordchar":(cl["wordchar"]["score"]["known_coverage"],cl["wordchar"]["inference_seconds"]),
      "FP-X53-cheap":(agg["cheap"]["correct"],agg["cheap"]["median_seconds"]),
      "FP-X53-rich":(agg["rich"]["correct"],agg["rich"]["median_seconds"]),
      "FP-X53-sec":(sec["cascade"]["correct"],sec["cascade"]["median_seconds"]),
      "FP-X61-rule":(sum(wi["summary"]["rule/"+k]["logical"] for k in ("one","none")),round(wi["timing"]["lexical_seconds"],3)),
      "FP-X61-learned":(sum(wi["summary"]["learned/"+k]["logical"] for k in ("one","none")),round(wi["timing"]["learned_seconds"],3)),
      "FP-X67-manh":(maze["queries"],maze["prefix"]["128"]["manhattan"]),
      "FP-X67-land":(maze["queries"],maze["prefix"]["128"]["landmark"]),
      "FP-X31-cheap":(logic["cheap_full_decided"],logic["cheap_ns"]),
      "FP-X31-dpll":(logic["determinate"],logic["dpll_ns"]),
      **{"FP-X79-"+k:(quant[p+"_ppl"],quant[p+"_bytes"]) for k,p in (("fp16","fp16"),("q8","q8_0"),("q4","q4_k_m"))},
      "FP-X78-base":(spec["matches"],spec["baseline_median_seconds"]),
      "FP-X78-spec":(spec["matches"],spec["spec_median_seconds"])
    }
    points=rows(root/"data/frontier_points.jsonl")
    assert len(points)==len(expected) and len({x["id"] for x in points})==len(points)
    point_checks=[]
    for p in points:
        ref=expected[p["id"]]
        point_checks.append(dict(id=p["id"],matches=math.isclose(p["quality_value"],ref[0],rel_tol=1e-12) and math.isclose(p["cost_value"],ref[1],rel_tol=1e-12)))
    # Cost boundary / additional quality dimensions materially change selection.
    rmap=runs["RUN-X67-heldout-001"]["metrics"]["maps"][1]
    additional={
      "clinc":{k:{"accepted_known":cl[k]["score"]["known_accepted"],"correct_known":cl[k]["score"]["known_correct"],"wrong_known":cl[k]["score"]["known_wrong"],"accepted_oos":cl[k]["score"]["oos_accepted"],"selective_accuracy":cl[k]["score"]["known_selective_accuracy"],"oos_recall":cl[k]["score"]["oos_recall"],"seconds":cl[k]["inference_seconds"]} for k in ("word","wordchar")},
      "agnews_matched_secondary":{k:{"correct":sec[k]["correct"],"seconds":sec[k]["median_seconds"],"seconds_per_correct":sec[k]["median_seconds"]/sec[k]["correct"]} for k in ("cheap","rich","cascade")},
      "map_random_counterpart":rmap["prefix"]["128"],
      "quant_generation":{k:{"ppl":quant[k+"_ppl"],"bytes":quant[k+"_bytes"],"rss_kib":quant[k+"_peak_rss_kb"],"tokens_per_s":quant[k+"_tg_tokens_per_s"]} for k in ("fp16","q8_0","q4_k_m")}
    }
    return dict(snapshot="PR2 ef8e9422d9fdcef73b02345e226de16f53111af6",grade_controls=grade_cases,frontier_controls=front_cases,grade_counts={g:list(allgrades.values()).count(g) for g in sorted(set(allgrades.values()))},grade_a_details=a_details,point_checks=point_checks,additional=additional)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--repo",type=Path,required=True)
    args=parser.parse_args()
    print(json.dumps(audit(args.repo),indent=2,sort_keys=True))
