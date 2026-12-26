"""Independent SQL projection census, plus runtime integrity challenges."""
import argparse,copy,hashlib,json,time,resource
from pathlib import Path
from tools.x243_scope_audit import make_db,requests,scope_rows,raw_fact,require
from tools.x244_scope_projection import ScopeProjection

def raw(x):return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def verify_projection(db,bundle,registry,current_root):
    reqs=requests(db);require(set(reqs)==set(bundle)==set(registry),"request census")
    for rid,req in reqs.items():
        e=bundle[rid];require(e["request"]==req and set(e["roles"])==set(req["roles"]),"request/role census")
        for role in req["roles"]:
            expected=sorted([raw_fact(r) for r in scope_rows(db,req,role)],key=lambda x:x["id"])
            require(e["roles"][role]==expected,"role inventory")
        require(registry[rid]==sha(raw(e)),"registry member")
    require(current_root==sha(raw(registry)),"trusted root")
    return sum(len(v) for e in bundle.values() for v in e["roles"].values())

def audit(a):
    t0=time.perf_counter();db=make_db(a.data)
    bb=a.bundle.read_bytes();rb=a.registry.read_bytes();bundle=json.loads(bb);registry=json.loads(rb)
    n=verify_projection(db,bundle,registry,a.root);t1=time.perf_counter()
    reqs=sorted(bundle);rid=reqs[0];other=reqs[1];role=next(r for r,v in bundle[rid]["roles"].items() if v)
    rejected=[]
    for mode in range(8):
        b,r=copy.deepcopy(bundle),copy.deepcopy(registry);root=a.root
        if mode==0:b[rid]["roles"][role].pop()
        if mode==1:b[rid]["roles"][role][0]["value"]="99999999"
        if mode==2:b[rid]=b[other]
        if mode==3:del b[rid]
        if mode==4:b["new_request"]=b[rid]
        if mode==5:
            b[rid]["roles"][role]=[]
            r[rid]=sha(raw(b[rid]))  # attacker rehashes projection and registry, not trusted root
        if mode==6:r[other]="0"*64
        if mode==7:root="1"*64 # mismatched current expected root
        try:ScopeProjection(raw(b),raw(r),root)
        except ValueError:rejected.append(mode)
    require(len(rejected)==8,"projection corruption passed")
    # Independently check direct request mismatch and wrong revision on a formerly valid package.
    projection=ScopeProjection(bb,rb,a.root)
    tape=json.loads(a.receipts.read_text())["receipts"]
    for e in tape:
        require(projection.verify(e["request"],e["proposal"])==e["decisions"]["complete"],"frozen receipt mismatch")
    valid=next(e for e in tape if e["decisions"]["complete"])
    req=copy.deepcopy(valid["request"]);req["snapshot"]="f"*64
    require(not projection.verify(req,valid["proposal"]),"request snapshot substitution")
    req=copy.deepcopy(valid["request"]);req["id"]=other
    require(not projection.verify(req,valid["proposal"]),"cross-request substitution")
    t2=time.perf_counter()
    return {"independent_projected_rows":n,"requests":len(reqs),"artifact_controls_rejected":len(rejected),"additional_request_controls_rejected":2,
            "receipt_decisions_checked":len(tape),"audit_seconds":{"sql_source_and_projection":t1-t0,"controls_and_receipts":t2-t1,"total":t2-t0},
            "audit_peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("data",type=Path);p.add_argument("bundle",type=Path);p.add_argument("registry",type=Path);p.add_argument("root");p.add_argument("receipts",type=Path)
    print(json.dumps(audit(p.parse_args()),sort_keys=True,indent=2))
