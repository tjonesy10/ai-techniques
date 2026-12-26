"""Rebind an advisory optimum only under a monotone domain restriction.

Input certificates are trusted outputs of the independent approval boundary;
a scope digest is not authentication or the proof of optimality.
"""
import hashlib
import json
from runtime.dependency_repair import Planner

def digest(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(",",":")).encode()).hexdigest()
def scope(py,before,goal,allowed,manifest):
    return dict(py=py,before=before,goal=goal,allowed={n:sorted(vs) for n,vs in allowed.items()},manifest=manifest,objective="min-changed-then-catalog-rank-v1")
def bind(s,result):
    return dict(scope=s,scope_hash=digest(s),result=result)
def check_binding(cert,s,planner):
    if not cert or cert["scope"]!=s or cert["scope_hash"]!=digest(s):return False
    result=cert["result"]
    # An infeasibility certificate is trusted only from the search/audit boundary.
    if result["status"]=="catalog-unsatisfiable":return result["plan"] is None and result["changes"] is None and not result["sources"]
    return planner.verify(result,s["before"],s["goal"])
def same_objective(old,new):
    k=("py","before","goal","manifest","objective")
    return all(old[x]==new[x] for x in k)
def subset(old,new):
    return set(old)==set(new) and all(set(new[n]).issubset(old[n]) for n in old)
def step(catalog,s,previous=None,policy="proof"):
    p=Planner(catalog,s["py"],s["allowed"])
    reuse=False
    if policy!="fresh" and previous is not None:
        old=previous["scope"]
        same=same_objective(old,s) and previous["scope_hash"]==digest(old)
        if same:
            result=previous["result"]
            can_use=(result["status"]=="advisory" and p.verify(result,s["before"],s["goal"]))
            if policy=="proof":
                reuse=subset(old["allowed"],s["allowed"]) and (can_use or result["status"]=="catalog-unsatisfiable")
            elif policy=="feasible":
                reuse=can_use
            else:raise ValueError("unknown reuse policy")
    if reuse:
        result=previous["result"]|{"nodes":0,"leaves":0}
    else:
        result=p.solve(s["before"],s["goal"])
    return bind(s,result)|{"reused":reuse}
