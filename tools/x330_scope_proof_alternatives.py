"""Synthetic positive proof DAG: complete alternative support paths, live scopes."""
import argparse,collections,hashlib,itertools,json,random,time
from pathlib import Path
TUPLES=tuple(itertools.product(range(3),range(4),range(3),range(2)))
VARIANTS=("original","revoked","expired","exhausted","missing","unrelated","revised_scope","uncommitted_graph","restored")
N=64

def digest(x):return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def root(i):return ("root",i)
def all_of(*nodes):return ("all",nodes)
def any_of(*nodes):return ("any",nodes)

def fixture(seed):
    rng=random.Random(730043+seed);chosen=rng.sample(list(TUPLES),3);roots={}
    for i in range(8):
        grants=set(rng.sample(list(TUPLES),rng.randint(5,15)))
        if i<6:grants.add(chosen[i//2])
        if i==6:grants.update(chosen)
        roots[i]={"scope":grants,"expiry":3,"remaining":1,"revoked":False}
    graph=all_of(root(6),any_of(all_of(root(0),root(1)),all_of(root(2),root(3)),all_of(root(4),root(5)),all_of(root(0),root(1),root(4))))
    return graph,roots
def change(graph,roots,variant):
    rs={k:{**v,"scope":set(v["scope"])} for k,v in roots.items()};tick=0;given=graph
    if variant=="revoked":rs[0]["revoked"]=True
    elif variant=="expired":rs[3]["expiry"]=0;tick=1
    elif variant=="exhausted":rs[4]["remaining"]=0
    elif variant=="missing":del rs[2]
    elif variant=="unrelated":rs[7]["revoked"]=True
    elif variant=="revised_scope":rs[1]["scope"]={q for q in rs[1]["scope"] if q[1]%2==1}
    elif variant=="uncommitted_graph":given=any_of(graph,root(7))
    # restored is the original committed graph and root scope.
    return given,rs,tick

def allowed(r,q,tick):
    return r is not None and not r["revoked"] and tick<=r["expiry"] and r["remaining"]>0 and q in r["scope"]
def ref(graph,roots,q,tick):
    """Independent direct boolean proof evaluator, not compiled DNF."""
    kind,nodes=graph
    if kind=="root":return allowed(roots.get(nodes),q,tick)
    terms=[ref(x,roots,q,tick) for x in nodes]
    if kind=="all":return all(terms)
    if kind=="any":return any(terms)
    raise ValueError(kind)

def compile_dnf(graph):
    kind,nodes=graph
    if kind=="root":return [frozenset([nodes])]
    sub=[compile_dnf(n) for n in nodes]
    clauses=set().union(*map(set,sub)) if kind=="any" else {frozenset().union(*parts) for parts in itertools.product(*sub)}
    # Only complete positive proof alternatives; supersets are redundant in this boolean grant model.
    return sorted([c for c in clauses if not any(d<c for d in clauses)],key=lambda c:(len(c),sorted(c)))
def root_ids(graph):
    kind,nodes=graph
    if kind=="root":return {nodes}
    return set().union(*(root_ids(n) for n in nodes))
def active(roots,tick):
    return {k:set(v["scope"]) if not v["revoked"] and tick<=v["expiry"] and v["remaining"]>0 else set() for k,v in roots.items()}
def evaluate(clauses,effective,q):
    return any(all(q in effective.get(i,()) for i in clause) for clause in clauses)
def field_union(ids,effective,q):
    union=set().union(*(effective.get(i,set()) for i in ids))
    return bool(union) and all(any(t[j]==q[j] for t in union) for j in range(len(q)))
def full_intersection(ids,effective,q):
    return all(q in effective.get(i,()) for i in ids)
def update_incremental(clauses,ids,effective,prior,previous_valid,valid):
    if not valid:return {q:False for q in TUPLES},0
    if prior is None or not previous_valid:
        return {q:evaluate(clauses,effective,q) for q in TUPLES},len(TUPLES)
    past,values=prior
    changed=set().union(*(past.get(i,set())^effective.get(i,set()) for i in ids))
    values=values.copy()
    for q in changed:values[q]=evaluate(clauses,effective,q)
    return values,len(changed)
def tally(counter,actual,truth):
    counter["correct"]+=sum(actual[q]==truth[q] for q in TUPLES)
    counter["false_release"]+=sum(actual[q] and not truth[q] for q in TUPLES)
    counter["needless_hold"]+=sum(truth[q] and not actual[q] for q in TUPLES)

def run(out,audit=False):
    counts=collections.Counter();policies={p:collections.Counter() for p in ("field_union","flat_intersection","cached_original","full_dnf","incremental_dnf")}
    timing=collections.Counter();rows=[]
    for seed in range(N):
        graph,roots=fixture(seed);signature=digest(graph);ids=root_ids(graph)
        t=time.process_time();clauses=compile_dnf(graph);timing["compile_cpu_s"]+=time.process_time()-t
        assert len(clauses)==3 and 7 not in ids
        counts["fixtures"]+=1;counts["minimal_proofs"]+=len(clauses)
        cached={q:ref(graph,roots,q,0) for q in TUPLES}
        prior=None;prevvalid=False
        for v in VARIANTS:
            given,rs,tick=change(graph,roots,v)
            valid=digest(given)==signature
            t=time.process_time();truth={q:valid and ref(graph,rs,q,tick) for q in TUPLES};timing["reference_cpu_s"]+=time.process_time()-t
            t=time.process_time();eff=active(rs,tick);full={q:valid and evaluate(clauses,eff,q) for q in TUPLES};timing["full_cpu_s"]+=time.process_time()-t
            t=time.process_time();inc,checked=update_incremental(clauses,ids,eff,prior,prevvalid,valid);timing["incremental_cpu_s"]+=time.process_time()-t
            assert full==inc==truth
            prior=(eff,inc);prevvalid=valid
            # Baselines using same live root set; ignore uncertified graph variants only when they too use the protected signature.
            pred={"field_union":{q:valid and field_union(ids,eff,q) for q in TUPLES},
                  "flat_intersection":{q:valid and full_intersection(ids,eff,q) for q in TUPLES},
                  "cached_original":cached,
                  "full_dnf":full,"incremental_dnf":inc}
            for p,a in pred.items():tally(policies[p],a,truth)
            counts["cases"]+=1;counts["decisions"]+=len(TUPLES);counts["allowable"]+=sum(truth.values());counts["full_checks"]+=len(TUPLES) if valid else 0;counts["incremental_checks"]+=checked;counts["invalid_graph_rejected"]+=not valid
            # All root scope/expiry state is synthetic, but archive compact hash plus per-case independent tallies.
            rows.append(dict(seed=seed,variant=v,graph=digest(given),committed=signature,valid=valid,
                active_digest=digest({k:sorted(v) for k,v in eff.items()}),allowable=sum(truth.values()),checked=checked,
                truth_digest=digest([truth[q] for q in TUPLES]),policy_digests={p:digest([a[q] for q in TUPLES]) for p,a in pred.items()},
                false_release={p:sum(a[q] and not truth[q] for q in TUPLES) for p,a in pred.items()},
                needless_hold={p:sum(truth[q] and not a[q] for q in TUPLES) for p,a in pred.items()}))
    c=policies["incremental_dnf"]
    gates={"all_fixtures":counts["fixtures"]==64,"all_cases":counts["cases"]==576,"all_decisions":counts["decisions"]==41472,
        "three_minimal_proofs_per_fixture":counts["minimal_proofs"]==192,
        "invalid_graph_rejected":counts["invalid_graph_rejected"]==64,
        "zero_false_release":c["false_release"]==0,"zero_needless_hold":c["needless_hold"]==0,
        "union_failure":policies["field_union"]["false_release"]>=1000,"flat_failure":policies["flat_intersection"]["needless_hold"]>=500,
        "cached_failure":policies["cached_original"]["false_release"]>=100,
        "incremental_checks_half":counts["incremental_checks"]<=0.5*counts["full_checks"]}
    report={"counts":dict(counts),"policies":{k:dict(v) for k,v in policies.items()},"gates":gates,"timing":dict(timing)}
    out.mkdir(parents=True,exist_ok=True)
    if audit:
        old=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        prev=json.loads((out/"report.json").read_text());assert old==rows and all(prev[k]==report[k] for k in ("counts","policies","gates"))
        for p in policies:
            assert policies[p]["false_release"]==sum(r["false_release"][p] for r in old)
            assert policies[p]["needless_hold"]==sum(r["needless_hold"][p] for r in old)
        (out/"audit.json").write_text(json.dumps({"verified_rows":len(rows),"verified_decisions":counts["decisions"]*len(policies),"repeat_timing":dict(timing)},indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--audit",action="store_true");a=p.parse_args();run(a.output,a.audit)
