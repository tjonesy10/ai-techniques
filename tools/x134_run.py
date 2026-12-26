import argparse,copy,hashlib,itertools,json,pathlib,resource,shutil,tempfile,time
from runtime.dependency_repair import Catalog,Planner
from runtime.repair_revalidation import bind,check_binding,digest,scope,step
from tools.x133_fetch import CATALOG
POLICIES=("fresh","feasible","proof")
def make_states(row,manifest):
    masks=[set(),{("httpcore","1.0.9"),("urllib3","2.2.3")},{("httpcore","1.0.9"),("urllib3","2.2.3"),("charset-normalizer","3.3.2")},{("urllib3","2.2.3"),("charset-normalizer","3.3.2")},{("urllib3","2.2.3"),("charset-normalizer","3.3.2"),("h11","0.14.0")},set(),set(),set()]
    for i,removed in enumerate(masks,1):
        allowed={n:[v for v in vs if (n,v) not in removed] for n,vs in CATALOG.items()}
        goal=dict(row["goal"])
        if i>=7:
            versions=CATALOG["requests"];goal["requests"]=versions[(versions.index(goal["requests"])+1)%len(versions)]
        yield scope(row["py"],row["before"],goal,allowed,manifest)

def run(assets,old_receipt,out):
    start=time.perf_counter()
    mbytes=(assets/"manifest.json").read_bytes();manifest=hashlib.sha256(mbytes).hexdigest()
    m=json.loads(mbytes);c=Catalog(assets,m)
    source=json.loads(old_receipt.read_text())["rows"]
    assert len(source)==216
    timings={};rows=[]
    for policy in POLICIES:
        now=time.perf_counter()
        for i,row in enumerate(source):
            prev=None
            for stage,s in enumerate(make_states(row,manifest),1):
                receipt=step(c,s,prev,policy)
                assert check_binding(receipt,s,Planner(c,s["py"],s["allowed"]))
                rows.append(receipt|dict(case=i,stage=stage,policy=policy))
                prev=receipt
        timings[policy]=time.perf_counter()-now
    controls={}
    first=next(r for r in rows if r["result"]["status"]=="advisory")
    s=first["scope"];p=Planner(c,s["py"],s["allowed"])
    alt=s|{"manifest":"0"*64};controls["wrong_manifest"]=not check_binding(first,alt,p)
    wrong_goal=s|{"goal":s["goal"]|{"requests":next(v for v in CATALOG["requests"] if v!=s["goal"]["requests"])}}
    controls["wrong_goal"]=not check_binding(first,wrong_goal,p)
    wrong_before=s|{"before":s["before"]|{"idna":next(v for v in CATALOG["idna"] if v!=s["before"]["idna"])}}
    controls["wrong_before"]=not check_binding(first,wrong_before,p)
    controls["forged_scope_hash"]=not check_binding(first|{"scope_hash":"0"*64},s,p)
    removed=copy.deepcopy(s);n="h11";removed["allowed"][n]=[v for v in s["allowed"][n] if v!=first["result"]["plan"][n]]
    controls["excluded_version"]=not check_binding(bind(removed,first["result"]),removed,Planner(c,removed["py"],removed["allowed"]))
    with tempfile.TemporaryDirectory() as tmp:
        dest=pathlib.Path(tmp)/"a";shutil.copytree(assets,dest)
        path=dest/(m[0]["name"]+"-"+m[0]["version"]+".json");raw=path.read_bytes();path.unlink()
        try:Catalog(dest,m)
        except OSError:controls["missing_source"]=True
        else:controls["missing_source"]=False
        path.write_bytes(raw+b" ")
        try:Catalog(dest,m)
        except ValueError:controls["corrupt_source"]=True
        else:controls["corrupt_source"]=False
    out.mkdir(parents=True,exist_ok=True)
    (out/"receipt.json").write_text(json.dumps(dict(rows=rows,controls=controls),sort_keys=True,separators=(",",":"))+"\n")
    timing=dict(policies_s=timings,wall_s=time.perf_counter()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/"timing.json").write_text(json.dumps(timing,indent=2)+"\n");print(timing)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("assets",type=pathlib.Path);p.add_argument("old_receipt",type=pathlib.Path);p.add_argument("out",type=pathlib.Path);a=p.parse_args();run(a.assets,a.old_receipt,a.out)
