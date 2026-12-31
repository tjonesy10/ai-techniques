import hashlib,json,time,sys
from copy import deepcopy
from tools.x598_backdoor import solve
from tools.x598_oracle import oracle,verify
from tools.x598_fixtures import exhaustive, EXAMPLES, prior_cases


def digest(result):
    return hashlib.sha256(json.dumps(result,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def run():
    cases=list(exhaustive())
    clocks={}
    arms={}
    for name,fn in (("moral",solve),("paths",oracle)):
        t,c=time.perf_counter(),time.process_time()
        arms[name]=[fn(case) for case in cases]
        clocks[name]={"wall_s":time.perf_counter()-t,"cpu_s":time.process_time()-c}
    equal=sum(a==b for a,b in zip(arms["moral"],arms["paths"],strict=True))
    if equal!=len(cases):
        first=next(i for i,(a,b) in enumerate(zip(arms["moral"],arms["paths"])) if a!=b)
        raise ValueError((first,cases[first],arms["moral"][first],arms["paths"][first]))
    t,c=time.perf_counter(),time.process_time()
    verified=sum(verify(case,r) for case,r in zip(cases,arms["moral"],strict=True))
    clocks["full_independent_verification"]={"wall_s":time.perf_counter()-t,"cpu_s":time.process_time()-c}
    examples={}
    for name,(case,expected) in EXAMPLES.items():
        r=solve(case)
        examples[name]=dict(sets=r["all_sets"],expected=expected,match=r["all_sets"]==expected,verified=verify(case,r),status=r["status"])
    regressions=[]
    for sid,case,ref,operational,has_query in prior_cases():
        r=solve(case)
        expected_skeleton=sorted([sorted(e) for e in ref["edges"]])
        expected_sets=sorted((sorted(v) for v in ref.get("valid_sets",[])),key=lambda s:(len(s),s))
        regressions.append(dict(scene_id=sid,has_query=has_query,graph_sha256=r["graph_sha256"],
                                skeleton_match=r["skeleton"]==expected_skeleton,sets_match=r["all_sets"]==expected_sets if has_query else None,
                                sets=r["all_sets"] if has_query else None,status=r["status"] if has_query else "SKELETON_ONLY",
                                publisher_identifiable=ref.get("identifiable"),prior_operational=operational,operational=r["operational"],
                                verified=verify(case,r)))
    valid=EXAMPLES["observed_confounder"][0]
    result=solve(valid)
    other=EXAMPLES["latent_confounder"][0]
    checks={}
    for name,key,value in (("changed_observation","observed",["X","Y"]),("changed_query","outcome","C"),
                           ("changed_edge","edges",[["X","C"],["C","Y"],["X","Y"]]),
                           ("cycle","edges",valid["edges"]+[["Y","C"]]),
                           ("unknown_node","edges",valid["edges"]+[["Z","X"]]),
                           ("duplicate_edge","edges",valid["edges"]+[valid["edges"][0]]),
                           ("duplicate_node","nodes",valid["nodes"]+["C"]),
                           ("unobserved_treatment","observed",["C","Y"])):
        wrong=deepcopy(valid);wrong[key]=value
        checks[name]=not verify(wrong,result)
    for name,key,value in (("substituted_answer","all_sets",[[]]),("changed_count","count",True),
                           ("authority","operational","RELEASE"),("nonid","status","NON_ID"),
                           ("different_digest","graph_sha256",solve(other)["graph_sha256"]),
                           ("changed_minimum","minimum_cardinality",[])):
        wrong=deepcopy(result);wrong[key]=value
        checks[name]=not verify(valid,wrong)
    data=dict(cases=len(cases),all_receipts_equal=equal,verified_receipts=verified,
              inputs_sha256=digest(cases),receipt_sha256=digest(arms["moral"]),
              valid_backdoor=sum(r["status"]=="VALID_BACKDOOR" for r in arms["moral"]),
              empty_valid=sum([] in r["all_sets"] for r in arms["moral"]),
              total_valid_sets=sum(r["count"] for r in arms["moral"]),
              different_minimal_semantics=sum(r["minimum_cardinality"]!=r["inclusion_minimal"] for r in arms["moral"]),
              examples=examples,prior=regressions,mutations=checks)
    return data,clocks
if __name__=="__main__":
    data,timing=run()
    print(json.dumps(data,indent=2,sort_keys=True))
    print(json.dumps(timing,sort_keys=True),file=sys.stderr)
