import collections
import copy
import hashlib
import json
import sys
import time
from pathlib import Path

def fingerprint(x):
    return hashlib.sha256(json.dumps(x, separators=(",", ":"), sort_keys=True).encode()).hexdigest()

def oracle(record):
    f = record["fixture"]
    assert fingerprint(f) == record["digest"]
    events, trace, cap = f["events"], f["trace"], f["cap"]
    expected = []
    # Independent, deliberately inefficient prefix replay; first occurrence order.
    for end in range(1, len(events) + 1):
        prefix = events[:end]
        ids = list(dict.fromkeys(e[0] for e in prefix))
        rows = [next(e for e in prefix if e[0] == ident) for ident in ids]
        expected.append({"receipts": rows, "total": sum(row[1] for row in rows)})
    actual = [s["total"] for s in trace]
    cap_ok = len(actual) == len(expected) and all(type(v) is int and 0 <= v <= cap for v in actual)
    flags = {"cap": cap_ok, "monotonic": cap_ok and actual == sorted(actual),
             "exact_cost": cap_ok and actual == [s["total"] for s in expected],
             "receipt": cap_ok and trace == expected}
    assert record["flags"] == flags
    return flags["receipt"], flags

def main(src, dest):
    start = time.process_time()
    data = json.loads(Path(src).read_text())
    rows = collections.defaultdict(lambda: collections.defaultdict(lambda: {"valid": 0, "invalid": 0, "valid_accepted": 0, "invalid_accepted": 0}))
    per = collections.defaultdict(lambda: collections.defaultdict(lambda: collections.Counter()))
    identities = set()
    receipts = []
    for rec in data["records"]:
        f = rec["fixture"]
        key = (f["seed"], f["case"], f["family"])
        assert key not in identities
        identities.add(key)
        valid, flags = oracle(rec)
        for arm, accepted in flags.items():
            m = rows[str(f["seed"])][arm]
            m["valid" if valid else "invalid"] += 1
            if accepted:
                m["valid_accepted" if valid else "invalid_accepted"] += 1
            if not valid:
                per[f["family"]][arm] += int(accepted)
            else:
                per[f["family"]]["valid"] += int(arm == "cap")
        receipts.append({"key": key, "valid": valid, "flags": flags, "digest": rec["digest"]})
    assert len(identities) == 2*128*14
    for seed in (39701,39702):
        for case in range(128):
            assert all((seed, case, name) in identities for name in ("intact","overwrite","undercharge","overcharge","exceed_cap","negative","double_retry","missing_receipt","wrong_amount","wrong_id","duplicate_receipt","reorder","truncate","noop"))
    rejected = {}
    for mode in ("digest", "flag", "trace"):
        bad = copy.deepcopy(data["records"][0])
        if mode == "digest":
            bad["digest"] = "0"*64
        elif mode == "flag":
            bad["flags"]["receipt"] = not bad["flags"]["receipt"]
        else:
            bad["fixture"]["trace"][0]["total"] += 1
            bad["digest"] = fingerprint(bad["fixture"])
        try:
            oracle(bad)
        except AssertionError:
            rejected[mode] = True
        else:
            rejected[mode] = False
    gates = {}
    for seed, arms in rows.items():
        gates[seed+"_valid"] = all(x["valid"] == x["valid_accepted"] for x in arms.values())
        gates[seed+"_exact_gain"] = arms["exact_cost"]["invalid_accepted"] < arms["monotonic"]["invalid_accepted"]
        gates[seed+"_receipt_gain"] = arms["receipt"]["invalid_accepted"] < arms["exact_cost"]["invalid_accepted"]
        gates[seed+"_zero_false"] = arms["receipt"]["invalid_accepted"] == 0
    gates["cap_misses_cost"] = per["undercharge"]["cap"] > 0
    gates["independent_audit"] = len(receipts) == 3584 and all(rejected.values())
    gates["cpu"] = data["arm_cpu"]["receipt"] <= 10*data["arm_cpu"]["cap"]
    result = {k:v for k,v in data.items() if k != "records"}
    result.update({"counts": rows, "family_invalid_accepts": per, "gates": gates, "corruptions": rejected,
                   "audited": len(receipts), "audit_cpu": time.process_time()-start,
                   "receipt_digest": fingerprint(receipts)})
    Path(dest).write_text(json.dumps(result, indent=2, sort_keys=True)+"\n")

if __name__ == "__main__":
    main(*sys.argv[1:])
