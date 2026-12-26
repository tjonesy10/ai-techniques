"""Aggregate local X104 receipts and timing without exporting row-level data."""
import argparse
import gzip
import hashlib
import json
import statistics
from collections import defaultdict
from pathlib import Path

def aggregate(root):
    r=json.loads(gzip.decompress((root/"receipt.gz").read_bytes()))
    repeat=(root/"repeat.gz").read_bytes()
    first=(root/"receipt.gz").read_bytes()
    other=json.loads(gzip.decompress(repeat))
    if len(r["cases"])!=len(other["cases"]) or r["rows"]!=other["rows"]:raise ValueError("repeat identity")
    delta=0
    for a,b in zip(r["cases"],other["cases"]):
        if any(a[k]!=b[k] for k in ("seed","budget","representation","arm","support","test")):raise ValueError("repeat context")
        delta=max(delta,max(abs(v-w) for v,w in zip(a["p"],b["p"])))
    if delta>1e-7:raise ValueError("repeat probability")
    audit=json.loads((root/"audit.json").read_text())
    if audit["receipt_sha256"]!=hashlib.sha256(first).hexdigest():raise ValueError("audit hash")
    timing=json.loads((root/"timing.json").read_text())
    by=defaultdict(list)
    for c,t in zip(r["cases"],timing["rates"]):
        fields=("budget","representation","arm")
        if any(c[k]!=t[k] for k in (*fields,"seed")):raise ValueError("timing context")
        key="/".join(str(c[k]) for k in fields)
        by[key].append((c,t))
    summary={}
    for k,items in by.items():
        v={m:statistics.mean(c["metrics"][m] for c,t in items) for m in items[0][0]["metrics"]}
        v.update(contexts=len(items),median_fit=statistics.median(t["fit"] for c,t in items),
                 median_cold=statistics.median(t["cold"] for c,t in items),
                 median_warm=statistics.median(t["warm"] for c,t in items),
                 median_fit_cold=statistics.median(t["fit"]+t["cold"] for c,t in items),
                 median_support_bytes=statistics.median(t["support_bytes"] for c,t in items))
        summary[k]=v
    arms=("historical","logistic","extra_trees","hist_gb","tabicl")
    best=max(arms,key=lambda a:summary[f"128/joint/{a}"]["auc"])
    baseline=max(arms[:-1],key=lambda a:summary[f"128/joint/{a}"]["auc"])
    joint_delta=summary[f"128/joint/{best}"]["auc"]-summary[f"128/onehop/{best}"]["auc"]
    model_delta=summary["128/joint/tabicl"]["auc"]-summary[f"128/joint/{baseline}"]["auc"]
    measurements={k:json.loads((root/(k+".time")).read_text()) for k in ("failed-setup","failed-date","candidate","audit","repeat")}
    resource_pass=(summary["128/joint/tabicl"]["median_fit_cold"]<=10 and measurements["candidate"]["peak_rss_kib"]<=2*1024*1024)
    return dict(audit=audit,metrics=summary,source_setup_seconds=timing["setup"],sql_feature_seconds=timing["extraction"],
                measurements=measurements,repeat_max_abs=delta,repeat_exact_bytes=first==repeat,
                best_joint=best,best_joint_traditional=baseline,joint_delta=joint_delta,tabicl_delta=model_delta,
                joint_gate=joint_delta>=.015,tabicl_gate=model_delta>=.015 and resource_pass,resource_gate=resource_pass)

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("local",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();a.out.write_text(json.dumps(aggregate(a.local),indent=2)+"\n")
