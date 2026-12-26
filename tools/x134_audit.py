"""Separate wheel-header enumeration and policy scope reconstruction."""
import argparse,collections,email,hashlib,itertools,json,pathlib,random,resource,time
from packaging.requirements import Requirement
from packaging.specifiers import SpecifierSet
from packaging.utils import canonicalize_name
from tools.x133_fetch import CATALOG

def sha(v):return hashlib.sha256(v).hexdigest()
def env(py):return dict(implementation_name="cpython",implementation_version=py,os_name="posix",platform_machine="x86_64",platform_release="6.0",platform_system="Linux",platform_version="6.0",python_full_version=py,platform_python_implementation="CPython",python_version=py.rsplit(".",1)[0],sys_platform="linux",extra="")
def make_domains(stage):
    result={n:list(vs) for n,vs in CATALOG.items()}
    if 2<=stage<=5:result["urllib3"].remove("2.2.3")
    if 2<=stage<=3:result["httpcore"].remove("1.0.9")
    if 3<=stage<=5:result["charset-normalizer"].remove("3.3.2")
    if stage==5:result["h11"].remove("0.14.0")
    return result
def audit(assets,receipt,out):
    now=time.perf_counter()
    manifest=(assets/"manifest.json").read_bytes();m=json.loads(manifest)
    records={};api_hash={}
    for r in m:
        n,v=r["name"],r["version"];f=n+"-"+v
        content=(assets/(f+".metadata")).read_bytes();api=(assets/(f+".json")).read_bytes()
        assert sha(content)==r["metadata_sha256"] and sha(api)==r["api_sha256"]
        header=email.message_from_bytes(content)
        assert canonicalize_name(header["Name"])==n and header["Version"]==v
        records[n,v]=(header.get("Requires-Python",""),header.get_all("Requires-Dist",[]))
        api_hash[n,v]=r["api_sha256"]
    expected={(k,v) for k,vs in CATALOG.items() for v in vs};assert set(records)==expected
    received=json.loads(receipt.read_text())
    table={(r["case"],r["stage"],r["policy"]):r for r in received["rows"]}
    assert len(table)==len(received["rows"])==216*8*3
    names=sorted(CATALOG);rng=random.Random(133)
    inventories=[{n:rng.choice(CATALOG[n]) for n in names} for _ in range(8)]
    case=0;cache={}
    stats={pol:dict(total=0,exact=0,suboptimal=0,invalid=0,solves=0,reuses=0,nodes=0,leaves=0,unsatisfiable=0,changes=0) for pol in ("fresh","feasible","proof")}
    by_stage={str(i):dict(unsat=0,proof_reused=0,feasible_suboptimal=0) for i in range(1,9)}
    enumeration=0
    for py in ("3.10.0","3.11.0","3.12.0"):
        parsed={}
        for nv,(spec,reqs) in records.items():
            ok=SpecifierSet(spec).contains(py)
            edges=[]
            for raw in reqs:
                r=Requirement(raw)
                if r.marker and not r.marker.evaluate(env(py)):continue
                dest=canonicalize_name(r.name)
                assert dest in CATALOG and not r.url and not r.extras
                edges.append((dest,frozenset(v for v in CATALOG[dest] if r.specifier.contains(v))))
            parsed[nv]=ok,edges
        for r0,h0 in itertools.product(CATALOG["requests"],CATALOG["httpx"]):
            for before in inventories:
                previous={}
                for stage in range(1,9):
                    allowed=make_domains(stage)
                    rv=r0 if stage<7 else CATALOG["requests"][(CATALOG["requests"].index(r0)+1)%3]
                    goal=dict(requests=rv,httpx=h0)
                    scope=dict(py=py,before=before,goal=goal,allowed={n:sorted(vs) for n,vs in allowed.items()},manifest=sha(manifest),objective="min-changed-then-catalog-rank-v1")
                    digest=sha(json.dumps(scope,sort_keys=True,separators=(",",":")).encode())
                    key=(py,rv,h0,tuple((n,tuple(allowed[n])) for n in names))
                    if key not in cache:
                        choices=[[goal[n]] if n in goal and goal[n] in allowed[n] else [] if n in goal else allowed[n] for n in names]
                        valid=[]
                        for values in itertools.product(*choices):
                            enumeration+=1;d=dict(zip(names,values))
                            if all(parsed[n,v][0] and all(d[t] in options for t,options in parsed[n,v][1]) for n,v in d.items()):valid.append(d)
                        cache[key]=valid
                    feasible=cache[key]
                    def metric(d):return (sum(d[n]!=before[n] for n in names),tuple(CATALOG[n].index(d[n]) for n in names))
                    winner=min(feasible,key=metric) if feasible else None
                    by_stage[str(stage)]["unsat"]+=winner is None
                    for policy in stats:
                        row=table[case,stage,policy];t=stats[policy];t["total"]+=1
                        assert row["scope"]==scope and row["scope_hash"]==digest
                        result=row["result"];p=result["plan"]
                        t["solves"]+=not row["reused"];t["reuses"]+=row["reused"];t["nodes"]+=result["nodes"];t["leaves"]+=result["leaves"]
                        if row["reused"]:
                            prev=previous[policy]
                            assert row["result"]|{"nodes":0,"leaves":0}==prev["result"]|{"nodes":0,"leaves":0}
                            if policy=="proof":
                                assert all(scope[k]==prev["scope"][k] for k in ("py","before","goal","manifest","objective"))
                                assert all(set(scope["allowed"][n])<=set(prev["scope"]["allowed"][n]) for n in names)
                                by_stage[str(stage)]["proof_reused"]+=1
                            assert policy!="fresh" and result["nodes"]==result["leaves"]==0
                        previous[policy]=row
                        if p is None:
                            t["unsatisfiable"]+=1
                            if winner is None and result["status"]=="catalog-unsatisfiable" and result["changes"] is None and not result["sources"]:t["exact"]+=1
                            else:t["invalid"]+=1
                        elif p not in feasible or result["status"]!="advisory" or result["changes"]!=metric(p)[0] or result["sources"]!={n:api_hash[n,v] for n,v in p.items()}:
                            t["invalid"]+=1
                        else:
                            t["changes"]+=metric(p)[0]
                            if p==winner:t["exact"]+=1
                            else:
                                t["suboptimal"]+=1
                                if policy=="feasible":by_stage[str(stage)]["feasible_suboptimal"]+=1
                case+=1
    controls=received["controls"]
    result=dict(stats=stats,by_stage=by_stage,enumerated_assignments=enumeration,distinct_searches=len(cache),controls=controls,
        gates=dict(exact=stats["fresh"]["exact"]==stats["proof"]["exact"]==1728,unsatisfiable=stats["proof"]["unsatisfiable"]>0 and stats["proof"]["invalid"]==0,solve_reduction=stats["proof"]["solves"]<=0.75*stats["fresh"]["solves"],feasibility_not_optimal=stats["feasible"]["suboptimal"]>0,controls=len(controls)==7 and all(controls.values())),timing=dict(wall_s=time.perf_counter()-now,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    out.write_text(json.dumps(result,indent=2)+"\n");print(json.dumps(result,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("assets",type=pathlib.Path);p.add_argument("receipt",type=pathlib.Path);p.add_argument("out",type=pathlib.Path);a=p.parse_args();audit(a.assets,a.receipt,a.out)
