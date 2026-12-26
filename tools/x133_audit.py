"""Independent evaluator: metadata from wheels, exhaustive finite lock inventories."""
import argparse
import email
import hashlib
import itertools
import json
import pathlib
import random
import resource
import time
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from packaging.version import Version
from tools.x133_fetch import CATALOG

def hash_bytes(b):return hashlib.sha256(b).hexdigest()
def env(p):
    return {"implementation_name":"cpython","implementation_version":p,"os_name":"posix",
        "platform_machine":"x86_64","platform_release":"6.0","platform_system":"Linux","platform_version":"6.0",
        "python_full_version":p,"platform_python_implementation":"CPython","python_version":p.rsplit(".",1)[0],
        "sys_platform":"linux","extra":""}

def audit(assets,receipt,out):
    begin=time.perf_counter()
    rows=json.loads((assets/"manifest.json").read_text())
    expected={(n,v) for n, vs in CATALOG.items() for v in vs}
    assert {(r["name"],r["version"]) for r in rows}==expected and len(rows)==len(expected)
    wheels={}; apis={}; source_hash={}
    for r in rows:
        n,v=r["name"],r["version"];f=n+"-"+v
        b=(assets/(f+".metadata")).read_bytes();a=(assets/(f+".json")).read_bytes()
        assert hash_bytes(b)==r["metadata_sha256"] and hash_bytes(a)==r["api_sha256"]
        m=email.message_from_bytes(b)
        assert canonicalize_name(m["Name"])==n and m["Version"]==v
        j=json.loads(a)["info"]
        assert canonicalize_name(j["name"])==n and j["version"]==v
        wheels[n,v]=(m.get("Requires-Python",""),m.get_all("Requires-Dist",[]))
        apis[n,v]=(j.get("requires_python") or "",j.get("requires_dist") or [])
        source_hash[n,v]=r["api_sha256"]
    received=json.loads(receipt.read_text())
    inv=[]
    rng=random.Random(133);names=sorted(CATALOG)
    for _ in range(8):inv.append(dict((k,rng.choice(CATALOG[k])) for k in names))
    idx={(r["py"],r["goal"]["requests"],r["goal"]["httpx"],r["inventory"]):r for r in received["rows"]}
    assert len(idx)==216
    res={"goals":0,"feasible":0,"unsatisfiable":0,"root_only_valid":0,"newest_valid":0,"root_only_more_changes":0,"newest_more_changes":0,"full_assignments":0,"valid_assignments":0,"candidate_nodes":0,"candidate_leaves":0,"changes":0,"newest_changes_when_both_valid":0,"candidate_changes_when_newest_valid":0,"metadata_mismatches":[]}
    independent_disagreements=[]
    compile_elapsed=search_elapsed=score_elapsed=0
    for py in ("3.10.0","3.11.0","3.12.0"):
        start=time.perf_counter()
        def normalize(item):
            spec,reqs=item
            allowed=Version(py) in SpecifierSet(spec)
            edges={}
            for text in reqs:
                r=Requirement(text)
                if r.marker and not r.marker.evaluate(env(py)):continue
                target=canonicalize_name(r.name)
                assert target in CATALOG and not r.url and not r.extras, (target,r)
                keep={v for v in CATALOG[target] if SpecifierSet(str(r.specifier)).contains(v)}
                edges[target]=edges.get(target,set(CATALOG[target]))&keep
            return allowed,edges
        w={k:normalize(v) for k,v in wheels.items()}
        a={k:normalize(v) for k,v in apis.items()}
        for k in sorted(w):
            if w[k]!=a[k]:res["metadata_mismatches"].append([py,*k])
        compile_elapsed+=time.perf_counter()-start
        def valid(vals):
            for p,v in vals.items():
                ok,edges=w[p,v]
                if not ok or any(vals[d] not in allowed for d,allowed in edges.items()):return False
            return True
        for rv,hv in itertools.product(CATALOG["requests"],CATALOG["httpx"]):
            start=time.perf_counter()
            domains=[([rv] if n=="requests" else [hv] if n=="httpx" else CATALOG[n]) for n in names]
            feasible=[]
            for versions in itertools.product(*domains):
                res["full_assignments"]+=1
                assignment=dict(zip(names,versions))
                if valid(assignment):
                    res["valid_assignments"]+=1
                    feasible.append(assignment)
            search_elapsed+=time.perf_counter()-start
            start=time.perf_counter()
            for i,before in enumerate(inv):
                r=idx[py,rv,hv,i]
                assert r["before"]==before and r["goal"]=={"requests":rv,"httpx":hv}
                def key(vals):
                    return sum(before[n]!=vals[n] for n in names),tuple(CATALOG[n].index(vals[n]) for n in names)
                winner=min(feasible,key=key) if feasible else None
                res["goals"]+=1;res["candidate_nodes"]+=r["nodes"];res["candidate_leaves"]+=r["leaves"]
                one=before|r["goal"];latest={n:CATALOG[n][-1] for n in names}|r["goal"]
                one_ok,latest_ok=valid(one),valid(latest)
                assert one_ok==r["root_only_valid"] and latest_ok==r["newest_valid"]
                res["root_only_valid"]+=one_ok;res["newest_valid"]+=latest_ok
                if winner is None:
                    res["unsatisfiable"]+=1
                    if r["status"]!="catalog-unsatisfiable" or r["plan"] is not None:independent_disagreements.append([py,rv,hv,i,"false feasible"])
                else:
                    res["feasible"]+=1;changes=key(winner)[0];res["changes"]+=changes
                    if one_ok and key(one)[0]>changes:res["root_only_more_changes"]+=1
                    if latest_ok:
                        res["newest_changes_when_both_valid"]+=key(latest)[0]
                        res["candidate_changes_when_newest_valid"]+=changes
                        if key(latest)[0]>changes:res["newest_more_changes"]+=1
                    if r["status"]!="advisory" or r["plan"]!=winner or r["changes"]!=changes or r["sources"]!={n:source_hash[n,v] for n,v in winner.items()}:
                        independent_disagreements.append([py,rv,hv,i,"wrong plan or citations"])
            score_elapsed+=time.perf_counter()-start
    # Distinguish full-product assignment checks from partial nodes; compare even more conservative candidate nodes.
    res["independent_disagreements"]=independent_disagreements
    res["controls"]=received["controls"]
    res["gates"]={
        "all_goals_exact":res["goals"]==216 and not independent_disagreements and not res["metadata_mismatches"],
        "source_linked_plan":not independent_disagreements and not res["metadata_mismatches"],
        "baseline_failure":res["root_only_valid"]<res["feasible"] or res["newest_valid"]<res["feasible"] or res["newest_more_changes"]>0,
        "controls":all(received["controls"].values()) and len(received["controls"])==7,
        "search":res["candidate_nodes"]<=res["full_assignments"]*0.5,
    }
    res["timing"]={"compile_s":compile_elapsed,"full_search_s":search_elapsed,"score_s":score_elapsed,"wall_s":time.perf_counter()-begin,"peak_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.write_text(json.dumps(res,indent=2)+"\n")
    print(json.dumps(res,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("assets",type=pathlib.Path);p.add_argument("receipt",type=pathlib.Path);p.add_argument("out",type=pathlib.Path);a=p.parse_args();audit(a.assets,a.receipt,a.out)
