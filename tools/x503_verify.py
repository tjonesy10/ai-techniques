"""Independent scalar replay for X503: compare source IDs, priorities and failure counts."""
import argparse
import gzip
import hashlib
import json
import math
from pathlib import Path

import pyarrow.parquet as pq

def sha(b):
    return hashlib.sha256(b).hexdigest()

def independent_order(group, model):
    def key(row):
        rid,obj,x=row
        if isinstance(model,str):
            score={"hash":0,"length":x[0],"missing":-x[12],"doc-missing":-x[15]}[model]
        else:
            score=model["beta"][0]+math.fsum(
                (x[i]-m)/s*b for i,m,s,b in zip(model["idx"],model["mean"],model["std"],model["beta"][1:]))
        return -round(score,10),sha(("X503-tie|"+obj).encode())
    return [row[0] for row in sorted(group["rows"],key=key)]

def accept_order(expected, claim):
    return len(set(claim))==len(claim) and expected==claim

def verify(audit,root,out):
    selections=json.loads((audit/"shards.json").read_text())
    files={f["stem"]:f for f in selections["shards"]}
    feature_raw=gzip.decompress((out/"features.json.gz").read_bytes())
    pred_raw=gzip.decompress((out/"predictions.json.gz").read_bytes())
    for raw,stem in [(feature_raw,"features"),(pred_raw,"predictions")]:
        if sha(raw)!=(out/(stem+".sha256")).read_text().strip():raise ValueError("digest mismatch")
    groups=json.loads(feature_raw);p=json.loads(pred_raw)
    reported=json.loads((out/"summary.json").read_text())["metrics"]
    independent=0;mutants=0
    for g in groups:
        if g["arm"]!="heldout":continue
        f=files[g["stem"]];path=root/f["path"]
        if sha(path.read_bytes())!=f["sha256"]:raise ValueError("file changed")
        wanted={r[0] for r in g["rows"]}
        labels={r["id"]:r["gold_label"] for r in pq.ParquetFile(path).read(columns=["id","gold_label"]).to_pylist() if r["id"] in wanted}
        if set(labels)!=wanted or any(v not in ("true","false") for v in labels.values()):raise ValueError("label schema")
        for arm,m in p["models"].items():
            expected=independent_order(g,m);found=p["heldout"][arm][g["stem"]]
            if not accept_order(expected,found):raise ValueError("rank mismatch")
            n=len(found);budget=(n+3)//4
            fcnt=sum(v=="false" for v in labels.values())
            observed=sum(labels[r]=="false" for r in found[:budget])
            actual=reported[arm]["detail"][g["stem"]]
            if (actual["n"],actual["budget"],actual["failures"],actual["found"])!=(n,budget,fcnt,observed):raise ValueError("count mismatch")
            controls=[found[1:]+found[:1],found[:-1],found[:-1]+found[:1],["invalid"]+found[1:]]
            if any(accept_order(expected,c) for c in controls):raise ValueError("mutated order accepted")
            independent+=1;mutants+=len(controls)
    record={"independent_family_arm_orders":independent,"rejected_order_mutations":mutants}
    (out/"verification.json").write_text(json.dumps(record,indent=2)+"\n")
    print(record)
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("audit",type=Path);ap.add_argument("root",type=Path);ap.add_argument("out",type=Path)
    a=ap.parse_args();verify(a.audit,a.root,a.out)
