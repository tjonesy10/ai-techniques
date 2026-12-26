"""Independent raw-source SQL projection and horizon authority attestation."""
import argparse,json,hashlib,time,resource
from pathlib import Path
from tools.x243_scope_audit import make_db,requests,scope_rows,raw_fact,require
from tools.x246_asof_audit import oracle

def raw(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def digest(x):return hashlib.sha256(raw(x)).hexdigest()
def attest(source,plan,out):
    t=time.perf_counter();db=make_db(source);reqs=requests(db);stages=json.loads(plan.read_bytes())
    require([s["horizon"] for s in stages]==["initial","plus370","final"],"stage list")
    roots=[]
    for stage in stages:
        h=stage["horizon"];envs={};reg={};desc={};props={}
        for base in reqs.values():
            x=oracle(db,base,h);req=x["target"]
            key=digest(dict(cik=req["cik"],start=req["start"],end=req["end"],roles=req["roles"],mode="coherent_latest_filing"))
            e={"request":req,"roles":{r:sorted([raw_fact(v) for v in scope_rows(db,req,r)],key=lambda x:x["id"]) for r in req["roles"]}}
            d=digest(e);envs[req["id"]]=e;reg[req["id"]]=d
            p=x["proposals"]["coherent_latest"];props[key]=p;desc[key]={"cutoff":x["cutoff"],"digest":d,"request_id":req["id"],"complete":int(p is not None)}
        root=digest({"horizon":h,"descriptors":desc,"registry":reg})
        expected={"horizon":h,"descriptors":desc,"envelopes":envs,"registry":reg,"proposals":props,"root":root}
        require(stage==expected,"independent stage attestation")
        roots.append({"horizon":h,"root":root,"registry_root":digest(reg)})
    out.write_bytes(raw(roots));return {"roots":roots,"scope_checks":sum(len(s["descriptors"]) for s in stages),"attestation_sha256":hashlib.sha256(out.read_bytes()).hexdigest(),"audit_wall_s":time.perf_counter()-t,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("plan",type=Path);p.add_argument("out",type=Path);a=p.parse_args();print(json.dumps(attest(a.data,a.plan,a.out),sort_keys=True,indent=2))
