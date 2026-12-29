"""Cross-cluster source adequacy check, reusing the X501 exact grouping audit."""
import argparse
import gzip
import json
from pathlib import Path
from x501_preflight import load_cohorts


def run(selection, root, out):
    r, cohorts = load_cohorts(selection, root)
    g = r["selected_groups"]
    r["admitted"] = (
        g["train"] >= 128 and g["validation"] >= 128 and g["shifted"] >= 128
        and r["calibration_groups"] >= 64 and r["tuning_groups"] >= 64
        and len(r["selected_cluster_counts"]["shifted"]) >= 4
        and g["matched"] == 0
    )
    r["evaluation_scope"] = "unseen file-stem clusters; NOT matched nor whole-domain transfer"
    dev_subjects = {s for v in r["shards"] if v["arm"] in ("train","validation") for s in v["subjects"]}
    test_subjects = {s for v in r["shards"] if v["arm"] == "shifted" for s in v["subjects"]}
    r["subject_overlap"] = {"subjects_development":len(dev_subjects),
                            "subjects_shifted":len(test_subjects),
                            "shared":len(dev_subjects & test_subjects)}
    out.mkdir(parents=True, exist_ok=True)
    (out/"source-audit.json").write_text(json.dumps(r,indent=2)+"\n")
    (out/"cohorts.json.gz").write_bytes(gzip.compress(json.dumps(cohorts,separators=(",",":")).encode(),mtime=0))
    print(json.dumps({k:v for k,v in r.items() if k not in ("shards","selected_cluster_counts")},indent=2))
    return r


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("selection",type=Path);p.add_argument("source_root",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args();run(json.loads(a.selection.read_text()),a.source_root,a.out)
