import copy
import hashlib
import json
import random
import resource
import sys
import time
from pathlib import Path

ARMS = ("cap", "monotonic", "exact_cost", "receipt")
FAMILIES = ("intact", "overwrite", "undercharge", "overcharge", "exceed_cap", "negative", "double_retry", "missing_receipt", "wrong_amount", "wrong_id", "duplicate_receipt", "reorder", "truncate", "noop")

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()

def fixtures():
    for seed in (39701, 39702):
        rng = random.Random(seed)
        for n in range(128):
            events = [[f"{seed}-{n}-{i}", rng.randint(2, 8)] for i in range(rng.randint(4, 10))]
            retry = rng.randrange(2, len(events))
            events.insert(retry, events[rng.randrange(retry)][:])
            if n % 2:
                events.append(events[rng.randrange(len(events))][:])
            total, ledger, seen, snapshots = 0, [], set(), []
            for ident, cost in events:
                if ident not in seen:
                    seen.add(ident)
                    total += cost
                    ledger.append([ident, cost])
                snapshots.append({"total": total, "receipts": copy.deepcopy(ledger)})
            cap = total + 10
            for family in FAMILIES:
                trace = copy.deepcopy(snapshots)
                at = len(trace) - 1
                if family == "overwrite":
                    trace[at]["total"] = events[at][1]
                elif family in ("undercharge", "overcharge"):
                    for s in trace[retry:]:
                        s["total"] += -1 if family == "undercharge" else 1
                elif family == "exceed_cap":
                    trace[at]["total"] = cap + 1
                elif family == "negative":
                    trace[at]["total"] = -1
                elif family == "double_retry":
                    for s in trace[retry:]:
                        s["total"] += events[retry][1]
                elif family == "missing_receipt":
                    trace[at]["receipts"].pop()
                elif family == "wrong_amount":
                    trace[at]["receipts"][0][1] += 1
                elif family == "wrong_id":
                    trace[at]["receipts"][0][0] = "not-in-source"
                elif family == "duplicate_receipt":
                    trace[at]["receipts"].append(trace[at]["receipts"][0][:])
                elif family == "reorder":
                    trace[at]["receipts"].reverse()
                elif family == "truncate":
                    trace.pop()
                yield {"seed": seed, "case": n, "family": family, "events": events, "cap": cap, "trace": trace}

def validate(fixture, arm):
    trace, events, cap = fixture["trace"], fixture["events"], fixture["cap"]
    if len(trace) != len(events):
        return False
    prior = 0
    seen = set()
    receipts = []
    for snapshot, (ident, charge) in zip(trace, events):
        total = snapshot["total"]
        if type(total) is not int or not 0 <= total <= cap:
            return False
        if arm == "monotonic" and total < prior:
            return False
        if arm in ("exact_cost", "receipt"):
            new = ident not in seen
            if total != prior + (charge if new else 0):
                return False
            seen.add(ident)
            if arm == "receipt":
                if new:
                    receipts.append([ident, charge])
                if snapshot["receipts"] != receipts:
                    return False
        prior = total
    return True

def main(path):
    start, wall = time.process_time(), time.monotonic()
    cases = list(fixtures())
    generation = time.process_time() - start
    arm_cpu = dict.fromkeys(ARMS, 0.0)
    records = []
    for index, fixture in enumerate(cases):
        flags = {}
        order = ARMS[index % len(ARMS):] + ARMS[:index % len(ARMS)]
        for arm in order:
            t = time.process_time()
            flags[arm] = validate(fixture, arm)
            arm_cpu[arm] += time.process_time() - t
        records.append({"fixture": fixture, "digest": digest(fixture), "flags": flags})
    output = {"arm_cpu": arm_cpu, "generation_cpu": generation, "combined_cpu": time.process_time()-start,
              "wall_seconds": time.monotonic()-wall, "rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              "records": records}
    Path(path).write_text(json.dumps(output, sort_keys=True))

if __name__ == "__main__":
    main(sys.argv[1])
