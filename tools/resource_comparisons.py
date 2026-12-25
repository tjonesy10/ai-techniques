"""Build scoped, reproducible pairwise resource comparisons from the run ledger.

These are selected historical comparisons, not a meta-analysis, price model or
cross-workload leaderboard. Ratios are never computed across different axes.
"""
from pathlib import Path
import argparse,json,math

def row(run,label,a,b,accepted_a,accepted_b,attempts,axis,unit,cost_a,cost_b,scope,limit):
    assert attempts>0 and 0<=accepted_a<=attempts and 0<=accepted_b<=attempts
    assert all(math.isfinite(x) and x>=0 for x in (cost_a,cost_b))
    return dict(run_id=run["id"],comparison=label,baseline=a,candidate=b,attempted=attempts,
        accepted_baseline=accepted_a,accepted_candidate=accepted_b,cost_axis=axis,unit=unit,
        total_baseline=cost_a,total_candidate=cost_b,
        relative_candidate_total=cost_b/cost_a if cost_a else None,
        baseline_per_accepted=cost_a/accepted_a if accepted_a else None,
        candidate_per_accepted=cost_b/accepted_b if accepted_b else None,
        quality_scope=scope,boundary_limit=limit,
        quality_count_noninferior=accepted_b>=accepted_a,
        axis_count_dominance=accepted_b>0 and accepted_b>=accepted_a and cost_b<=cost_a and (accepted_b>accepted_a or cost_b<cost_a),
        full_cost_dominance=None,energy_j=None,direct_usd=None)
def build(runs):
    # Comparisons intentionally pin specific historical runs, not whichever
    # rerun happens to be appended last. Inventory may include later runs.
    pinned = {
        f"X{i:02d}": f"RUN-X{i:02d}-{'heldout' if i in (39,40,46,47,50) else 'dev'}-001"
        for i in (8,19,20,24,39,40,43,44,45,46,47,48,49,50)
    }
    indexed={r["id"]:r for r in runs if r["status"]=="completed"}
    by={k:indexed[v] for k,v in pinned.items() if v in indexed}
    out=[]
    def emit(id,label,a,b,qa,qb,n,axis,unit,ca,cb,scope,limit):
        out.append(row(by[id],label,a,b,qa,qb,n,axis,unit,ca,cb,scope,limit))
    def m(id):return by[id]["metrics"]
    x=m("X08")
    emit("X08","Durable workflow replay","keyed replay","keyed checkpoint",x["keyed_replay"]["accepted"],x["keyed_checkpoint"]["accepted"],12,"effect calls","calls",x["keyed_replay"]["calls"],x["keyed_checkpoint"]["calls"],"All registered recovery cases; zero duplicate effects both","Local cooperating destination, elapsed/storage/human effort not matched")
    x=m("X19")["ascending"];a=x["final_metrics"]["replay"]["seen_correct"];b=x["final_metrics"]["stats"]["seen_correct"]
    for axis,unit,ka,kb in (("training rows","rows","replay_fit_rows","stats_fit_rows"),("fit/update elapsed","seconds","replay_fit_seconds","stats_update_seconds"),("compressed state","bytes","raw_replay_bytes","checkpoint_bytes")):
        emit("X19","Class-incremental learning ascending","full replay","sufficient statistics",a,b,4500,axis,unit,x[ka],x[kb],"Final seen-class correct predictions; exact replay agreement","Timing excludes checkpoint/other overhead; storage raw versus statistics, not full provenance parity")
    x=m("X20")
    emit("X20","Reversible learning","fresh replay","exact statistic edits",x["paired_predictions"],x["paired_predictions"],x["paired_predictions"],"vectorized rows","rows",x["batch_replay_rows"],x["initial_vectorized_rows"],"Paired predictions matched reference, not absolute correctness","Update/provenance/raw-retention overhead excluded, raw baseline excludes audit metadata")
    emit("X20","Reversible learning","active raw replay","exact statistic edits",x["paired_predictions"],x["paired_predictions"],x["paired_predictions"],"compressed state","bytes",x["final_active_raw_bytes"],x["final_candidate_bytes"],"Paired predictions matched reference, not absolute correctness","Compared candidate provenance against active raw without equivalent audit; no total storage equivalence")
    x=m("X24")["all"];a=x["union_exact"];b=x["fractional_exact"]
    for axis,unit,key in (("elapsed","seconds","seconds"),("expanded nodes","nodes","expanded_nodes")):
        emit("X24","Exact composition search","union bound","fractional bound",a["optimal"],b["optimal"],48,axis,unit,a[key],b[key],"Exact optimum attained","Synthetic finite search, different per-node complexity")
    x=m("X39")
    for axis,unit,ka,kb in (("elapsed","ns","bfs_ns","astar_ns"),("expanded nodes","nodes","bfs_expanded","astar_expanded")):
        emit("X39","External STRIPS planning","BFS","A*",x["pairs"],x["pairs"],x["pairs"],axis,unit,x[ka],x[kb],"Equivalent valid shortest plans on fixed 32 tasks","No real execution or full workflow cost")
    x=m("X40")["methods"];a=x["fresh"];b=x["bridge"]
    emit("X40","Disturbance repair","fresh exact","bounded bridge",a["optimal"],b["optimal"],a["valid"],"elapsed","ns",a["ns"],b["ns"],"Accepted = exact shortest path (all valid, bridge sometimes longer)","Bridge fails no-regret floor; not an equal-quality savings")
    x=m("X43")["arms"];a=x["PreNormLoop-0.6B/structured/3"];b=x["ARLoop-0.6B/structured/3"]
    emit("X43","Few-shot equation completion","PreNormLoop three passes","ARLoop three passes",a["correct"],b["correct"],a["total"],"forward elapsed","seconds",a["seconds"],b["seconds"],"Correct digit; small synthetic cases","Cold load and exact baseline timing not included")
    x=m("X44")["stats"]
    for size in (0,256):
        a=x[f"exact_flat/padding-{size}"];b=x[f"inventory_flat/padding-{size}"]
        for axis,unit,key in (("wire bytes","bytes","wire_bytes"),("messages","messages","messages")):
            emit("X44",f"Evidence relay padding {size}","full flat","inventory flat",a["correct"],b["correct"],a["cases"],axis,unit,a[key],b[key],"Synthetic exact source decisions","Trusted manifest; no actual network or LLM cost")
    x=m("X45")["totals_by_policy_contract"]
    for contract in ("decision","audit"):
        a=x[f"full|{contract}"];b=x[f"projected|{contract}"]
        for axis,key in (("serialized bytes","bytes"),("messages","messages")):
            emit("X45",f"Projection {contract}","full","projected",a["correct"],b["correct"],a["count"],axis,key,a[key],b[key],"Exact accepted decision with contract-required body when applicable","Synthetic trusted manifest; no real network or model")
    x=m("X46")["stats"]
    for arm,best in (("native","source_push"),("seventeen","source_offer")):
        for variant in ("verbatim","reworded"):
            a=x[f"full|{arm}|{variant}"];b=x[f"{best}|{arm}|{variant}"]
            for axis,key in (("serialized bytes","bytes"),("messages","messages")):
                emit("X46",f"HiddenBench {arm} {variant}","full",best,a["complete"],b["complete"],a["cases"],axis,key,a[key],b[key],"Source completeness only, NOT answer accuracy","Privileged canonical source IDs; selected protocol after observation, descriptive")
    if "X47" in by:
        x=m("X47")["arms"];a=x["duplicate"];b=x["union"]
        for axis,unit,key in (("prompt tokens","tokens","tokens"),("model call elapsed","seconds","seconds")):
            emit("X47","HiddenBench model decision","repeated common evidence","unique union",a["correct"],b["correct"],a["calls"],axis,unit,a[key],b[key],"Exact choice accuracy; paired task/order coverage","One tiny checkpoint, no multi-agent discussion or full system cost")
    if "X48" in by:
        x=m("X48")["stats"];a=x["confidence1|all"];b=x["parallel4|all"]
        for axis,unit,key in (("forward+scoring elapsed","seconds","seconds"),("model forwards","forwards","forwards")):
            emit("X48","Masked diffusion commitment","confidence-one","parallel-four",a["correct_tokens"],b["correct_tokens"],48,axis,unit,a[key],b[key],"Exact reconstructed tokens, one exact sentence per arm","Authored ambiguous target reconstruction; elapsed excludes model load")
    if "X49" in by:
        x=m("X49")["groups"]["all"]
        for axis,unit,ka,kb in (("candidate checks","checks","brute_checks","hybrid_checks"),("model+scan elapsed","seconds","brute_seconds","hybrid_seconds")):
            emit("X49","Exact constraint witness","lexical exact","MDLM ranked then exact fallback",x["brute_found"],x["hybrid_found"],x["cases"],axis,unit,x[ka],x[kb],"Legal witnesses; both exhaust all infeasible cases","Small explicit constraints; setup and separate cardinality certificates excluded")
    if "X50" in by:
        x=m("X50")["stats"]
        for model in ("qwen","mdlm"):
            a=x[f"{model}|body|all"];b=x[f"{model}|full|all"]
            for axis,unit,key in (("input tokens","tokens","tokens"),("decision elapsed","seconds","seconds")):
                emit("X50",f"{model} question sensitivity","body-only forced choice","full question",a["correct"],b["correct"],a["calls"],axis,unit,a[key],b[key],"Exact expression execution; source question vs omitted","24 label-balanced public tasks and two orders; setup excluded")
    return out
def inventory(runs):
    # Report presence of explicit numeric resource candidates, not inferred units
    # or equivalent scope. A numeric key is not automatically a comparable metric.
    def walk(x,path=""):
        if isinstance(x,dict):
            for k,v in x.items():yield from walk(v,path+"/"+k)
        elif isinstance(x,list):
            for i,v in enumerate(x):yield from walk(v,path+"/"+str(i))
        elif type(x) in (float,int):yield path
    categories={"elapsed":("seconds","_ns","_ms","elapsed","latency"),"memory_storage":("bytes","rss","kib","mib"),"model_tokens":("tokens",),"operations":("calls","expanded","attempts","dispatch","reads","computed","fit_rows"),"messages":("messages",)}
    out=[]
    for r in runs:
        if int(r["experiment_id"][1:])<18:continue
        paths=list(walk(r.get("metrics",r.get("models",{}))))
        fields={c:[p for p in paths if any(n in p.rsplit("/",1)[-1].lower() for n in needles)] for c,needles in categories.items()}
        out.append({"run_id":r["id"],"status":r["status"],"candidate_numeric_paths":fields,"has_explicit_wall_power":r.get("wall_power_w") is not None,"has_explicit_total_energy":r.get("total_energy_j") is not None,"cost_note":r.get("cost"),"direct_cost_usd":r.get("direct_cost_usd"),"human_review_minutes":r.get("human_review_minutes"),"report":r.get("report")})
    return out
def main():
    p=argparse.ArgumentParser();p.add_argument("--ledger",type=Path,default=Path("data/runs.jsonl"));p.add_argument("--out",type=Path);a=p.parse_args()
    runs=[json.loads(x) for x in a.ledger.read_text().splitlines()]
    report={"scope":"Scoped axis/accepted-count comparisons; not cross-workload rankings or fully loaded cost; selected after outcomes; inventory field candidates are not validated measures.","comparisons":build(runs),"inventory":inventory(runs)}
    raw=json.dumps(report,indent=2)+"\n"
    if a.out:a.out.write_text(raw)
    else:print(raw,end="")
if __name__=="__main__":main()
