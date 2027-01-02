"""Freeze the pinned, isolated X684 singleton input cohorts without outputs."""
import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path
from tools.x684_entailment_components import PINS, read, assess
from tools.x671_qasc_source import QASC, SCIQ, open_pinned, norm, digest

EXPECTED = "5b7144de75981276337b8e7cab0d0ca8f3f7e9acaaba26d7cb66512ef5ae57ff"

def isolated(splits, prior):
    rows = [row for rs in splits.values() for row in rs]
    ids = Counter(i for i, q, keys in rows)
    texts = Counter(k for i, q, keys in rows for k in keys)
    return [i for i, q, keys in splits["dev"]
            if ids[i] == 1 and all(texts[k] == 1 for k in keys) and not keys & prior]

def sha(s):
    return hashlib.sha256(s.encode("utf-8")).hexdigest()

def freeze(ids, expected=EXPECTED, n=31, qn=12):
    if len(ids) != n or len(set(ids)) != n or digest(sorted([i] for i in ids)) != expected:
        raise ValueError("roster identity")
    ranked = sorted(ids, key=lambda i: (sha("X685-entailmentbank-v1\0"+i), i))
    return {s: {"count": len(group), "id_sha256": sorted(map(sha, group)),
                "roster_sha256": digest(sorted(group))}
            for s, group in (("qualification", ranked[:qn]), ("reserve", ranked[qn:]))}

def verify(ids, manifest, expected=EXPECTED, n=31, qn=12):
    independently_ranked = sorted((sha("X685-entailmentbank-v1\0"+i), i) for i in ids)
    if len(ids) != n or digest(sorted([i] for i in ids)) != expected:
        raise ValueError("independent identity")
    q = {i for _, i in independently_ranked[:qn]}
    r = set(ids) - q
    if len(q) != qn or len(r) != n-qn or q & r:
        raise ValueError("partition")
    for s, group in (("qualification", q), ("reserve", r)):
        if manifest[s] != {"count": len(group), "id_sha256": sorted(map(sha, group)),
                           "roster_sha256": digest(sorted(group))}:
            raise ValueError("manifest mismatch")
    if set(manifest) != {"qualification", "reserve"}:
        raise ValueError("manifest schema")

def main(root, qroot, sroot):
    splits = {s: read((root/(s+".jsonl")).read_bytes(), pin) for s,pin in PINS.items()}
    prior = set()
    for s,pin in QASC.items():
        cols = ["question"] if s=="test" else ["question","fact1","fact2"]
        for row in open_pinned(qroot,s,pin).read(columns=cols).to_pylist():
            prior.update(norm(v) for v in row.values())
    for s,pin in SCIQ.items():
        for row in open_pinned(sroot,s,pin).read(columns=["question","support"]).to_pylist():
            prior.update(norm(v) for v in row.values())
            if isinstance(row["support"],str):
                prior.update(norm(v) for v in re.split(r"(?<=[.!?])\s+",row["support"]))
    prior.discard("")
    original = assess(splits, prior)
    if (len(prior), original["eligible_rows"], original["eligible_components"],
        original["eligible_size_distribution"], original["eligible_components_sha256"]) != (100259,31,31,{1:31},EXPECTED):
        raise ValueError("X684 mismatch")
    ids = isolated(splits, prior)
    manifest = freeze(ids)
    reverse = {s: list(reversed(rows)) for s,rows in reversed(list(splits.items()))}
    verify(isolated(reverse, prior), manifest)
    return dict(eligible_components_sha256=EXPECTED, prior_normalized_keys=len(prior),
                manifest=manifest, partition_gate=True, cohort_admission="METADATA_FROZEN",
                proof_fields_selected=0, label_fields_selected=0, model_forwards=0)

if __name__ == "__main__":
    print(json.dumps(main(*(Path(x) for x in sys.argv[1:4])),sort_keys=True))
