import argparse
import itertools
import json
import pathlib
import random
import resource
import shutil
import tempfile
import time
from runtime.dependency_repair import Catalog,Planner,sha
from tools.x133_fetch import CATALOG

def main(assets,out):
    t=time.perf_counter()
    manifest=json.loads((assets/"manifest.json").read_text())
    c=Catalog(assets,manifest)
    if c.versions != {n:list(vs) for n,vs in CATALOG.items()}: raise ValueError("catalog mismatch")
    rng=random.Random(133)
    inventories=[{n:rng.choice(CATALOG[n]) for n in sorted(CATALOG)} for _ in range(8)]
    parse=time.perf_counter()-t
    rows=[]
    compile_s=solve_s=0
    for py in ("3.10.0","3.11.0","3.12.0"):
        z=time.perf_counter()
        p=Planner(c,py)
        compile_s+=time.perf_counter()-z
        for rv,hv in itertools.product(CATALOG["requests"],CATALOG["httpx"]):
            goal=dict(requests=rv,httpx=hv)
            for i,before in enumerate(inventories):
                z=time.perf_counter()
                res=p.solve(before,goal)
                solve_s+=time.perf_counter()-z
                if res["status"]=="advisory":assert p.verify(res,before,goal)
                root_only=before|goal
                newest={n:vs[-1] for n,vs in c.versions.items()}|goal
                res.update(py=py,goal=goal,inventory=i,before=before,
                    root_only_valid=p.valid(root_only,goal),root_only_changes=p.objective(root_only,before)[0],
                    newest_valid=p.valid(newest,goal),newest_changes=p.objective(newest,before)[0])
                rows.append(res)
    controls={}
    with tempfile.TemporaryDirectory() as tmp:
        a=pathlib.Path(tmp);shutil.copytree(assets,a/"x");a=a/"x"
        first=manifest[0];stem=first["name"]+"-"+first["version"]; api=a/(stem+".json"); meta=a/(stem+".metadata")
        original=api.read_bytes()
        def fails(label,fn):
            try:fn()
            except (ValueError,OSError,KeyError):controls[label]=True
            else:controls[label]=False
        api.write_bytes(original+b" ")
        fails("corrupt_api",lambda:Catalog(a,manifest))
        api.write_bytes(original);mbytes=meta.read_bytes();meta.unlink()
        fails("missing_wheel",lambda:Catalog(a,manifest));meta.write_bytes(mbytes)
        swapped=(assets/(manifest[-1]["name"]+"-"+manifest[-1]["version"]+".json")).read_bytes()
        api.write_bytes(swapped)
        altered=[dict(x) for x in manifest];altered[0]["api_sha256"]=sha(swapped)
        fails("swapped_identity",lambda:Catalog(a,altered))
        api.write_bytes(original)
        meta.write_bytes(mbytes+b" ")
        fails("corrupt_wheel",lambda:Catalog(a,manifest))
    sample=next(r for r in rows if r["status"]=="advisory")
    p=Planner(c,sample["py"]);goal=sample["goal"];before=sample["before"]
    wrong=goal|{"requests":next(v for v in CATALOG["requests"] if v!=goal["requests"])}
    controls["wrong_goal"]=not p.verify(sample,before,wrong)
    forged=sample|{"sources":sample["sources"]|{"httpx":"0"*64}}
    controls["forged_hash"]=not p.verify(forged,before,goal)
    invalid=sample|{"plan":sample["plan"]|{"h11":"9999"}}
    controls["invalid_plan"]=not p.verify(invalid,before,goal)
    result=dict(rows=rows,controls=controls)
    out.mkdir(parents=True,exist_ok=True)
    (out/"receipt.json").write_text(json.dumps(result,sort_keys=True,separators=(",",":"))+"\n")
    timing=dict(parse_s=parse,compile_s=compile_s,solve_s=solve_s,wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/"timing.json").write_text(json.dumps(timing,indent=2)+"\n")
    print(timing)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("assets",type=pathlib.Path);p.add_argument("out",type=pathlib.Path);a=p.parse_args();main(a.assets,a.out)
