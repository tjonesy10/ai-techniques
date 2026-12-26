"""Read-only verifier for the lab's published protocol, implementation, and receipt commitments."""
import argparse,base64,collections,gzip,hashlib,json,re,subprocess,time
from pathlib import Path
from tools.validate_prereg import payload_hash
ROOT=Path(__file__).resolve().parents[1]
IDS=("RUN-X308-heldout-001","RUN-X310-dev-001","RUN-X311-heldout-001","RUN-X312-heldout-001","RUN-X313-retrospective-001","RUN-X314-heldout-001","RUN-X315-dev-002","RUN-X318-dev-001","RUN-X316-heldout-001","RUN-X319-dev-001","RUN-X317-heldout-001","RUN-X321-dev-001","RUN-X320-heldout-001","RUN-X322-heldout-001","RUN-X324-dev-001","RUN-X325-dev-001","RUN-X326-dev-001","RUN-X323-dev-001","RUN-X327-heldout-001","RUN-X328-dev-001")
def digest(b):return hashlib.sha256(b).hexdigest()
def jhash(x):return digest(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode())
def module_paths(command):
    return sorted({m.replace(".","/")+".py" for m in re.findall(r"python(?:3)? -m (tools\.\w+)",command)}|set(re.findall(r"python(?:3)? (tools/[\w]+\.py)",command)))
def get_records():
    runs={r["id"]:r for r in map(json.loads,(ROOT/"data/runs.jsonl").read_text().splitlines())}
    pre={r["id"]:r for r in map(json.loads,(ROOT/"data/preregistrations.jsonl").read_text().splitlines())}
    return [(runs[i],pre[runs[i]["preregistration_id"]]) for i in IDS]
def manifest():
    return [dict(id=r["id"],run_digest=jhash(r),prereg_digest=jhash(p),
                 code_commit=r["frozen_implementation_commit"],protocol_commit=r["registered_protocol_commit"],
                 pre_path=r["preregistration"],module_paths=module_paths(r["command"]),
                 report=r["report"],code_sha256=r["implementation_sha256"],pre_hash=p["frozen_hash"],receipt_sha256=r["metrics"]["receipt_sha256"])
            for r,p in get_records()]
def show(commit,path):
    assert re.fullmatch(r"[0-9a-f]{40}",commit)
    assert not path.startswith("/") and ".." not in Path(path).parts
    result=subprocess.run(["git","show",commit+":"+path],cwd=ROOT,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    return result.stdout if result.returncode==0 else None
def local(path):
    p=ROOT/path;return p.read_bytes() if p.is_file() else None
def sha_or_none(b):return digest(b) if b is not None else None
def receipt_files(report):
    d=(ROOT/report).parent
    return sorted({*d.glob("*rows*.jsonl"),*d.glob("*rows*.jsonl.gz.b64")})
def receipt_bytes(path):
    raw=path.read_bytes()
    if path.name.endswith(".gz.b64"):return gzip.decompress(base64.b64decode(raw))
    return raw
def verify(expected,observed):
    code=[k for k,v in observed["frozen_modules"].items() if v==expected["code_sha256"]]
    current=[k for k,v in observed["current_modules"].items() if v==expected["code_sha256"]]
    pres=observed["historical_pre"]
    prebound=bool(pres and pres["declared"]==pres["calculated"]==expected["pre_hash"] and observed["current_pre"]==expected["pre_hash"])
    receipts=[k for k,v in observed["receipt_hashes"].items() if v==expected["receipt_sha256"]]
    return dict(code_paths=code,current_code_paths=current,prereg_bound=prebound,receipt_paths=receipts,
                closure=bool(code and prebound and receipts))
def altered(h):return ("0" if h[0]!="0" else "1")+h[1:]
def observes(m):
    oldpre=show(m["protocol_commit"],m["pre_path"])
    try:
        p=json.loads(oldpre) if oldpre is not None else None
        old={"declared":p["frozen_hash"],"calculated":payload_hash(p)} if p else None
    except (TypeError,ValueError,KeyError):old=None
    cur=local(m["pre_path"])
    try:
        p=json.loads(cur) if cur is not None else None
        cur=payload_hash(p) if p and p["frozen_hash"]==payload_hash(p) else None
    except (TypeError,ValueError,KeyError):cur=None
    return dict(frozen_modules={x:sha_or_none(show(m["code_commit"],x)) for x in m["module_paths"]},
                current_modules={x:sha_or_none(local(x)) for x in m["module_paths"]},historical_pre=old,current_pre=cur,
                receipt_hashes={str(x.relative_to(ROOT)):digest(receipt_bytes(x)) for x in receipt_files(m["report"])})
def run(out,audit=False):
    frozen=json.loads((ROOT/"runs/X332-dev-001/manifest.json").read_text())
    assert manifest()==frozen, "input run records changed; do not silently substitute"
    counts=collections.Counter();rows=[];start=time.process_time();wall=time.perf_counter()
    for m in frozen:
        z=observes(m);v=verify(m,z);counts["runs"]+=1
        counts["frozen_code_bound"]+=bool(v["code_paths"]);counts["current_code_bound"]+=bool(v["current_code_paths"]);counts["prereg_bound"]+=v["prereg_bound"]
        counts["receipts_bound"]+=bool(v["receipt_paths"]);counts["complete_closure"]+=v["closure"]
        counts["current_only_code"]+=bool(v["current_code_paths"] and not v["code_paths"])
        counts["historical_only_code"]+=bool(v["code_paths"] and not v["current_code_paths"])
        mutations=[]
        for field,check in (("code_sha256","code_paths"),("pre_hash","prereg_bound"),("receipt_sha256","receipt_paths")):
            wrong={**m,field:altered(m[field])}
            outcome=verify(wrong,z);shape=all(re.fullmatch(r"[0-9a-f]{64}",wrong[f]) for f in ("code_sha256","pre_hash","receipt_sha256"))
            rejected=not bool(outcome[check]);counts["mutations"]+=1;counts["digest_rejected"]+=rejected;counts["shape_accepts"]+=shape
            # Only count mutation discrimination where original binding actually passed.
            if v[check]:counts["valid_original_mutations"]+=1;counts["valid_mutations_rejected"]+=rejected
            mutations.append(dict(field=field,shape_accepts=shape,digest_rejects=rejected,original_bound=bool(v[check])))
        rows.append(dict(id=m["id"],run_digest=m["run_digest"],observed=z,verification=v,mutations=mutations))
    gates={"all_runs":counts["runs"]==20,"code_coverage":counts["frozen_code_bound"]>=16,"protocol_coverage":counts["prereg_bound"]>=18,"receipt_coverage":counts["receipts_bound"]>=18,
           "complete_closure":counts["complete_closure"]>=16,"all_mutations":counts["mutations"]==60,
           "all_mutation_rejected":counts["digest_rejected"]==60,"valid_original_mutations_rejected":counts["valid_mutations_rejected"]==counts["valid_original_mutations"],
           "shape_baseline_failure":counts["shape_accepts"]==60}
    report={"counts":dict(counts),"gates":gates,"cpu_s":time.process_time()-start,"wall_s":time.perf_counter()-wall}
    out.mkdir(parents=True,exist_ok=True)
    if audit:
        old=[json.loads(l) for l in (out/"rows.jsonl").read_text().splitlines()]
        prev=json.loads((out/"report.json").read_text());assert old==rows and all(prev[k]==report[k] for k in ("counts","gates"))
        assert sum(r["verification"]["closure"] for r in old)==counts["complete_closure"]
        assert sum(m["digest_rejects"] for r in old for m in r["mutations"])==counts["digest_rejected"]
        (out/"audit.json").write_text(json.dumps({"verified_runs":len(rows),"verified_mutations":counts["mutations"],"repeat_cpu_s":report["cpu_s"],"repeat_wall_s":report["wall_s"]},indent=2)+"\n")
    else:
        (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
        (out/"rows.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--prepare-only",action="store_true");p.add_argument("--audit",action="store_true");a=p.parse_args()
    if a.prepare_only:
        a.output.mkdir(parents=True,exist_ok=True);(a.output/"manifest.json").write_text(json.dumps(manifest(),indent=2,sort_keys=True)+"\n")
    else:run(a.output,a.audit)
