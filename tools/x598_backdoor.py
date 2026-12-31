"""Bounded textbook backdoor reasoning. This does not identify effects in general."""
from itertools import combinations
import hashlib
import json


def canonical(case):
    if type(case) is not dict or set(case) != {"nodes", "edges", "observed", "treatment", "outcome"}:
        raise ValueError("graph schema")
    nodes, edges, obs = (case[k] for k in ("nodes", "edges", "observed"))
    x, y = case["treatment"], case["outcome"]
    if any(type(v) is not list for v in (nodes, edges, obs)):
        raise ValueError("graph lists")
    if not 2 <= len(nodes) <= 10 or any(type(n) is not str or not n for n in nodes+obs+[x,y]):
        raise ValueError("node names")
    ns, os = set(nodes), set(obs)
    if len(ns)!=len(nodes) or len(os)!=len(obs) or not os<=ns or x==y or not {x,y}<=os:
        raise ValueError("vertices/observations/query")
    if any(type(e) is not list or len(e)!=2 or any(type(n) is not str or n not in ns for n in e) or e[0]==e[1] for e in edges):
        raise ValueError("edges")
    es=set(map(tuple,edges))
    if len(es)!=len(edges):
        raise ValueError("duplicate edge")
    pending=set(nodes)
    while pending:
        ready=pending-{b for a,b in es if a in pending}
        if not ready:
            raise ValueError("cycle")
        pending-=ready
    return dict(nodes=sorted(ns),edges=[list(e) for e in sorted(es)],observed=sorted(os),treatment=x,outcome=y)


def identity(c):
    return hashlib.sha256(json.dumps(c,sort_keys=True,separators=(",",":")).encode()).hexdigest()


def closure(seed,edges):
    reached=set(seed)
    while True:
        nxt=reached|{b for a,b in edges if a in reached}
        if nxt==reached:
            return reached
        reached=nxt


def separated(x,y,z,cut):
    anc=closure({x,y}|z,[(b,a) for a,b in cut])
    moral={n:set() for n in anc}
    for n in anc:
        parents={a for a,b in cut if b==n and a in anc}
        for a in parents:
            moral[n].add(a)
            moral[a].add(n)
            moral[a].update(parents-{a})
    seen=set(z)
    stack=[x]
    while stack:
        n=stack.pop()
        if n in seen:
            continue
        if n==y:
            return False
        seen.add(n)
        stack.extend(moral[n]-seen)
    return True


def solve(case):
    c=canonical(case)
    x,y=c["treatment"],c["outcome"]
    eligible=sorted(set(c["observed"])-{y}-closure({x},c["edges"]))
    cut=[(a,b) for a,b in c["edges"] if a!=x]
    valid=[list(s) for k in range(len(eligible)+1) for s in combinations(eligible,k) if separated(x,y,set(s),cut)]
    return receipt(c,valid)


def receipt(c,valid):
    minimum=[s for s in valid if len(s)==len(valid[0])] if valid else []
    inclusion=[s for s in valid if not any(set(t)<set(s) for t in valid)]
    return dict(contract="textbook-backdoor-v1",graph_sha256=identity(c),
                status="VALID_BACKDOOR" if valid else "NO_VALID_BACKDOOR", operational="HOLD",
                all_sets=valid,count=len(valid),minimum_cardinality=minimum,inclusion_minimal=inclusion,
                skeleton=sorted([sorted(e) for e in c["edges"]]))
