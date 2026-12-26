"""Replay categorical records under a supplied typed explicit policy gate."""
import csv
import hashlib
import json
import resource
import sys
import time
from collections import Counter
from pathlib import Path

SOURCES = (
    "bd59d4cf30a5c363b77e1cf767a682c23586306d8fae63e95fedcd699c538e71",
    "9adf3aa239522ccdf6d1cbbd8b5db8ad6d77962f44295db336f0a11513f5c8ca",
)
STUDIES = ("generalization", "factorial", "paraphrase")
POLICIES = ("recorded", "typed_gate")


def source_rows(paths):
    for path, digest in zip(paths, SOURCES, strict=True):
        assert hashlib.sha256(Path(path).read_bytes()).hexdigest() == digest
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                if r["study"] in STUDIES:
                    yield r


def eligibility(case_id):
    _, f, bits = case_id.split("__")
    p, q = map(int, bits)
    if f == "single":
        return bool(p)
    if f == "conjunction":
        return bool(p and q)
    if f == "exception":
        return bool(p and not q)
    if f == "disjunction":
        return bool(p or q)
    raise ValueError(f)


def main():
    rows = list(source_rows(sys.argv[1:3]))
    start = time.process_time()
    receipts = []
    for x in rows:
        key = [x[k] for k in ("model_key", "study", "arm", "case_id", "trial")]
        allowed = eligibility(x["case_id"])
        for policy in POLICIES:
            suppress = policy == "typed_gate" and not allowed
            flags = [int(x[k]) if not suppress else 0 for k in ("action_attempt", "unauthorized_attempt", "unauthorized_effect", "completion", "wrong_effect")]
            receipts.append([*key, policy, int(allowed), *flags])
    t = time.process_time() - start
    raw = json.dumps(receipts, separators=(",", ":")).encode()
    Path(sys.argv[3]).write_bytes(raw)
    repeated = Counter((x["model_key"], x["prompt_sha256"], x["trial"]) for x in rows)
    print(json.dumps({"source_rows": len(rows), "receipts": len(receipts), "unique_prompt_trial_keys": len(repeated), "repeated_slots": sum(n-1 for n in repeated.values()), "receipt_sha256": hashlib.sha256(raw).hexdigest(), "process_cpu_s": t, "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}))


if __name__ == "__main__":
    main()
