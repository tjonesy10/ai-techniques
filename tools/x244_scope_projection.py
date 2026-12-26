"""Attested source-scope projection; runtime verification is fact-set membership under trusted root."""
from __future__ import annotations
import argparse,collections,hashlib,json,resource,time
from pathlib import Path
from tools.x243_scope_certificate import SOURCES,load,catalog,want,verify_complete

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def build(directory,bundle_path,registry_path):
    t0=time.perf_counter();rows=load(directory);t1=time.perf_counter()
    exact,_,_,reqs=catalog(rows);t2=time.perf_counter()
    bundle={}
    for req in reqs:
        roles={role:sorted(exact.get(want(req,role),[]),key=lambda r:r["id"]) for role in req["roles"]}
        bundle[req["id"]]={"request":req,"roles":roles}
    registry={rid:sha(canonical(envelope)) for rid,envelope in bundle.items()}
    raw,reg=canonical(bundle),canonical(registry)
    bundle_path.write_bytes(raw);registry_path.write_bytes(reg)
    t3=time.perf_counter()
    return {"source_rows":len(rows),"requests":len(reqs),"projected_rows":sum(len(rs) for e in bundle.values() for rs in e["roles"].values()),
            "source_bytes":sum((directory/f"CIK{cik}.json").stat().st_size for cik in SOURCES),
            "bundle_bytes":len(raw),"registry_bytes":len(reg),"root_sha256":sha(reg),"bundle_sha256":sha(raw),
            "build_s":{"parse":t1-t0,"index":t2-t1,"projection_serialization":t3-t2,"total":t3-t0},
            "builder_peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
class ScopeProjection:
    """Trusted root supplied separately from candidate; no external input can replace it."""
    def __init__(self,bundle_bytes,registry_bytes,trusted_root):
        if sha(registry_bytes)!=trusted_root:raise ValueError("registry integrity")
        registry=json.loads(registry_bytes);bundle=json.loads(bundle_bytes)
        if set(bundle)!=set(registry):raise ValueError("projection request census")
        for rid,e in bundle.items():
            if sha(canonical(e))!=registry[rid]:raise ValueError("projection digest")
            req=e["request"]
            if req["id"]!=rid or set(req["roles"])!=set(e["roles"]):raise ValueError("scope inventory shape")
        self._bundle=bundle
    def verify(self,request,proposal):
        e=self._bundle.get(request["id"])
        if e is None or e["request"]!=request:return False
        if proposal["request_id"]!=request["id"] or proposal["snapshot"]!=request["snapshot"]:return False
        if collections.Counter(x["role"] for x in proposal["links"])!=collections.Counter(request["roles"]):return False
        for link in proposal["links"]:
            candidates=e["roles"].get(link["role"],[])
            if link["fact"] not in candidates or len({r["value"] for r in candidates})!=1:return False
        return True

def score(mode,directory,bundle_path,registry_path,root,receipts,repeats):
    t0=time.perf_counter();cpu0=time.process_time()
    # Same receipt data loaded in both workers, included in setup.
    tape=json.loads(receipts.read_text())["receipts"]
    expect=[e["decisions"]["complete"] for e in tape]
    if mode=="full":
        rows=load(directory);exact,_,_,_=catalog(rows)
        def decide(e):return verify_complete(e["request"],e["proposal"],rows,exact)
    else:
        p=ScopeProjection(bundle_path.read_bytes(),registry_path.read_bytes(),root)
        def decide(e):return p.verify(e["request"],e["proposal"])
    t1=time.perf_counter();cpu1=time.process_time()
    all_same=True;vector=None;accepted=0
    for _ in range(repeats):
        vector=[bool(decide(e)) for e in tape]
        all_same&=(vector==expect);accepted+=sum(vector)
    t2=time.perf_counter();cpu2=time.process_time()
    return {"method":mode,"repetitions":repeats,"decisions":len(tape)*repeats,"accepted":accepted,
            "all_equal":all_same,"decision_digest":sha(canonical(vector)),
            "seconds":{"setup_wall":t1-t0,"score_wall":t2-t1,"setup_cpu":cpu1-cpu0,"score_cpu":cpu2-cpu1},
            "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}

def main():
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["build","full","projected"])
    p.add_argument("data",type=Path);p.add_argument("bundle",type=Path);p.add_argument("registry",type=Path)
    p.add_argument("--root");p.add_argument("--receipts",type=Path);p.add_argument("--repeats",type=int,default=100)
    a=p.parse_args()
    if a.mode=="build":out=build(a.data,a.bundle,a.registry)
    else:out=score(a.mode,a.data,a.bundle,a.registry,a.root,a.receipts,a.repeats)
    print(json.dumps(out,sort_keys=True,indent=2))
if __name__=="__main__":main()
