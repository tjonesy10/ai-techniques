"""Second source-only sampling design: breadth-first cross-cluster transfer."""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path
from x501_select import MANIFEST_SHA, REVISION, FIELDS, select

EVAL_CAP = 256 * 1024**2
TRAIN_CAP = 256 * 1024**2


def select_transfer(manifest_bytes):
    prior = select(manifest_bytes)
    meta = [{k: f[k] for k in FIELDS} for f in json.loads(manifest_bytes)["files"]]
    stems = collections.defaultdict(dict)
    for f in meta:
        if f["task"] != "routing":
            continue
        m = re.fullmatch(r"data/(train|validation|test)/routing-([0-9a-f]+)-0000\.parquet", f["path"])
        if m:
            stems[m[2]][f["split"]] = f
    train_stems = prior["matched_clusters"]
    other = sorted((s for s in stems if len(stems[s]) == 3 and s not in train_stems),
                   key=lambda s: hashlib.sha256(("X502-v1\0"+s).encode()).digest())
    # Six reused train-only chunks plus validation across 36 source clusters.
    # Test uses all 41 remaining clusters, independent of model selection.
    dev = train_stems + other[:30]
    shift = other[30:]
    assert len(dev) == 36 and len(shift) == 41
    selected = [{**stems[s]["train"], "cluster": s, "arm": "matched"} for s in train_stems]
    train_bytes = sum(f["bytes"] for f in selected)
    evaluation = ([{**stems[s]["validation"], "cluster": s, "arm": "matched"} for s in dev]
                  + [{**stems[s]["test"], "cluster": s, "arm": "shifted"} for s in shift])
    eval_bytes = sum(f["bytes"] for f in evaluation)
    if train_bytes > TRAIN_CAP or eval_bytes > EVAL_CAP:
        raise ValueError("source byte ceiling exceeded; do not adapt after labels")
    return {"revision": REVISION, "manifest_sha256": MANIFEST_SHA,
            "train_cap_bytes":TRAIN_CAP, "eval_cap_bytes":EVAL_CAP,
            "train_bytes": train_bytes, "eval_bytes": eval_bytes,
            "train_clusters":train_stems,"dev_clusters":dev,"shifted_clusters":shift,
            "shards":selected+evaluation}


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("manifest",type=Path);p.add_argument("out",type=Path)
    a=p.parse_args()
    a.out.write_text(json.dumps(select_transfer(a.manifest.read_bytes()),indent=2)+"\n")
