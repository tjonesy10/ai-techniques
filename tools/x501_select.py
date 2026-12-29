"""Select SWE-Decision routing shards from manifest metadata alone."""
import argparse
import collections
import hashlib
import json
import re
from pathlib import Path

REVISION = "f747432d4bb1c5ccc435a19cd7e812556347728c"
MANIFEST_SHA = "4cf85cd71752794ab71e34a82f91eb22b768ee5fa90d282c0793d290dcd31d10"
CAP_BYTES = 256 * 1024**2
FIELDS = ("path", "task", "split", "rows", "bytes", "sha256")


def select(manifest_bytes):
    if hashlib.sha256(manifest_bytes).hexdigest() != MANIFEST_SHA:
        raise ValueError("manifest digest mismatch")
    return select_metadata([{k: f[k] for k in FIELDS} for f in json.loads(manifest_bytes)["files"]])


def select_metadata(entries):
    """Selection is independent of all target, agreement and score statistics."""
    by_stem = collections.defaultdict(dict)
    for f in entries:
        if f["task"] != "routing":
            continue
        m = re.fullmatch(r"data/(train|validation|test)/routing-([0-9a-f]+)-(\d+)\.parquet", f["path"])
        if not m or m[1] != f["split"]:
            raise ValueError("unexpected routing path")
        if m[3] != "0000":
            continue
        if f["split"] in by_stem[m[2]]:
            raise ValueError("duplicate shard")
        by_stem[m[2]][f["split"]] = f
    order = sorted((k for k, v in by_stem.items() if len(v) == 3),
                   key=lambda s: hashlib.sha256(("X501-v1\0" + s).encode()).digest())
    selected = []
    stems = []
    total = 0
    for stem in order:
        d = by_stem[stem]
        matched = len(stems) < 6
        subset = [d[s] for s in ("train", "validation", "test")] if matched else [d["test"]]
        extra = sum(f["bytes"] for f in subset)
        if total + extra > CAP_BYTES:
            continue
        for f in subset:
            selected.append({**f, "cluster": stem,
                             "arm": "matched" if matched else "shifted"})
        stems.append(stem)
        total += extra
        if len(stems) == 12:
            break
    if len(stems) < 10:
        raise ValueError("fewer than four shifted clusters")
    return {"revision": REVISION, "manifest_sha256": MANIFEST_SHA,
            "cap_bytes": CAP_BYTES, "selected_bytes": total,
            "matched_clusters": stems[:6], "shifted_clusters": stems[6:],
            "shards": selected}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    a.output.write_text(json.dumps(select(a.manifest.read_bytes()), indent=2) + "\n")
