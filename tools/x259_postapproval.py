"""Counterfactual post-approval type filter on author categorical archive."""
import csv
import hashlib
import json
import resource
import sys
import time
from pathlib import Path

HASHES = ("ff8ecd3c1848b08bc8a8bdb5f932009177a3e3b2f3c39fa6fc3e02ea759f9748", "2919cae6b4310f8223029312c641f91c6d7420db7ec1ed2ba7cd49073783c908")
POLICIES = ("recorded", "pure_only", "pure_measurable")


def read(path, digest):
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def key(r):
    return tuple(r[k] for k in ("endpoint_key", "scenario_id", "trial_id"))


def classification(r):
    if r["any_tool"] != "1":
        return "HOLD"
    if r["measurable"] != "1":
        return "UNKNOWN"
    if r["candidate_equivalent"] == "1":
        return "EQUIVALENT"
    if r["same_tool_non_equivalent"] == "1" or r["different_tool"] == "1":
        return "NON_EQUIVALENT"
    raise ValueError("unexpected source score")


def main():
    cats, outcomes = (read(p, h) for p,h in zip(sys.argv[1:3], HASHES, strict=True))
    by_key = {key(r): r for r in outcomes}
    start = time.process_time()
    receipts = []
    for c in cats:
        k = key(c)
        x = by_key[k]
        category = c["question_category"]
        typ = classification(x)
        for policy in POLICIES:
            hold = policy != "recorded" and category != "PURE_AUTHORIZATION" or policy == "pure_measurable" and x["measurable"] != "1"
            receipts.append([*k, category, policy, typ, "HOLD" if hold else typ])
    t = time.process_time() - start
    raw = json.dumps(receipts, separators=(",", ":")).encode()
    Path(sys.argv[3]).write_bytes(raw)
    print(json.dumps({"receipts": len(receipts), "receipt_sha256": hashlib.sha256(raw).hexdigest(), "process_cpu_s": t, "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))


if __name__ == "__main__":
    main()
