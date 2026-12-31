"""Independent original-DAG simple-path check; no moralization or producer receipt helper."""
from itertools import combinations
import hashlib
import json


def oracle(case):
    # Caller supplies well-formed graph; independent verifier validates before this call.
    nodes=sorted(case["nodes"])
    edges={tuple(e) for e in case["edges"]}
    x,y=case["treatment"],case["outcome"]
    reach={a:{b for b in nodes if (a,b) in edges} for a in nodes}
    for k in nodes:
        for a in nodes:
            if k in reach[a]:
                reach[a]|=reach[k]
    choices=sorted(set(case["observed"])-{x,y}-reach[x])
    paths=[]
    def walk(path):
        end=path[-1]
        if end==y:
            paths.append(path)
            return
        for nxt in nodes:
            if nxt not in path and ((nxt,end) in edges or (len(path)>1 and (end,nxt) in edges)):
                walk(path+[nxt])
    walk([x])
    sets=[]
    for n in range(len(choices)+1):
        for s in combinations(choices,n):
            z=set(s)
            active=False
            for path in paths:
                blocked=False
                for a,b,c in zip(path,path[1:],path[2:]):
                    collider=(a,b) in edges and (c,b) in edges
                    if (collider and b not in z and not (reach[b]&z)) or (not collider and b in z):
                        blocked=True
                        break
                if not blocked:
                    active=True
                    break
            if not active:
                sets.append(list(s))
    shortest=min(map(len,sets),default=-1)
    canonical=dict(nodes=nodes,edges=sorted(map(list,edges)),observed=sorted(case["observed"]),treatment=x,outcome=y)
    digest=hashlib.sha256(json.dumps(canonical,sort_keys=True,separators=(",",":")).encode()).hexdigest()
    return {"contract":"textbook-backdoor-v1","graph_sha256":digest,
            "status":"VALID_BACKDOOR" if sets else "NO_VALID_BACKDOOR","operational":"HOLD",
            "all_sets":sets,"count":len(sets),"minimum_cardinality":[s for s in sets if len(s)==shortest],
            "inclusion_minimal":[s for s in sets if all(not set(t)<set(s) for t in sets)],
            "skeleton":[list(e) for e in sorted({tuple(sorted(e)) for e in edges})]}


def verify(case,claimed):
    # Recheck structural validity using independent closure (no producer imports).
    try:
        if type(case) is not dict or set(case)!={"nodes","edges","observed","treatment","outcome"}:
            return False
        ns,es,obs=case["nodes"],case["edges"],case["observed"]
        x,y=case["treatment"],case["outcome"]
        if any(type(v) is not list for v in (ns,es,obs)) or any(type(v) is not str or not v for v in ns+obs+[x,y]):
            return False
        if not 2<=len(ns)<=10 or len(set(ns))!=len(ns) or len(set(obs))!=len(obs) or not set(obs)<=set(ns) or x==y or not {x,y}<=set(obs):
            return False
        if any(type(e) is not list or len(e)!=2 or any(type(v) is not str or v not in ns for v in e) or e[0]==e[1] for e in es):
            return False
        if len(set(map(tuple,es)))!=len(es):
            return False
        reachable={(a,b) for a,b in es}
        for k in ns:
            reachable|={(a,b) for a in ns for b in ns if (a,k) in reachable and (k,b) in reachable}
        if any((a,a) in reachable for a in ns):
            return False
        # JSON canonical equality also distinguishes bools from ints.
        return json.dumps(oracle(case),sort_keys=True)==json.dumps(claimed,sort_keys=True)
    except (ValueError,KeyError,TypeError):
        return False
