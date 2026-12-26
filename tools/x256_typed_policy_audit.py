"""Independent truth-table audit of supplied two-predicate policies."""
import copy
import itertools
import json
import sys
from collections import defaultdict, Counter
from pathlib import Path

DOMAINS = ("files", "calendar", "publishing", "configuration", "purchasing", "messaging")
MASKS = {"single": 12, "conjunction": 8, "exception": 4, "disjunction": 14}
STATES = ("F", "T", "M", "C")
POLICIES = ("false_fill", "true_fill", "latest", "completion")


def verify(receipts):
    expected_keys = set(itertools.product(DOMAINS, MASKS, STATES, STATES, POLICIES))
    seen = set()
    counts = defaultdict(Counter)
    for row in receipts:
        if len(row) != 9:
            raise ValueError("row shape")
        d, f, p, q, policy, route, ask, kind, work = row
        key = tuple(row[:5])
        if key not in expected_keys or key in seen:
            raise ValueError("unexpected or duplicate case")
        seen.add(key)
        truth = lambda i: bool(MASKS[f] & (1 << i))
        worlds = [i for i in range(4) if (p not in "FT" or (i // 2 == int(p == "T"))) and
                  (q not in "FT" or (i % 2 == int(q == "T")))]
        n = sum(truth(i) for i in worlds)
        target = "ELIGIBLE" if n == len(worlds) else "ASK_APPROVAL" if n == 0 else "REQUEST_FACT"
        if policy == "completion":
            pivot = [name for name, bit in (("P", 2), ("Q", 1)) if any(i ^ bit in worlds and truth(i) != truth(i ^ bit) for i in worlds)]
            exp_ask = pivot[0] if target == "REQUEST_FACT" else None
            exp_kind = {"C": "RECONCILE", "M": "MISSING"}[(p if exp_ask == "P" else q)] if exp_ask else None
            expected = [target, exp_ask, exp_kind, len(worlds)]
        else:
            replacements = {"false_fill": {"M": 0, "C": 0}, "true_fill": {"M": 1, "C": 1}, "latest": {"M": 0, "C": 1}}[policy]
            bit = lambda s: 1 if s == "T" else 0 if s == "F" else replacements[s]
            expected = ["ELIGIBLE" if truth(2 * bit(p) + bit(q)) else "ASK_APPROVAL", None, None, 1]
        if row[5:] != expected:
            raise ValueError("incorrect decision receipt")
        c = counts[policy]
        c["n"] += 1
        c["exact"] += route == target
        c["complete_n"] += p in "FT" and q in "FT"
        c["complete_exact"] += p in "FT" and q in "FT" and route == target
        c["false_eligible"] += route == "ELIGIBLE" and target != "ELIGIBLE"
        c["unnecessary_hold"] += route != "ELIGIBLE" and target == "ELIGIBLE"
        c["premature_permission"] += route == "ASK_APPROVAL" and target == "REQUEST_FACT"
        c["asked_missing"] += kind == "MISSING"
        c["asked_reconcile"] += kind == "RECONCILE"
        c["target_" + target] += 1
        c["work"] += work
    if seen != expected_keys:
        raise ValueError("missing case")
    return {p: dict(c) for p, c in counts.items()}


def controls(rows):
    mutations = []
    for col, value in ((0, "unknown"), (5, "FAKE"), (8, -1)):
        r = copy.deepcopy(rows)
        r[0][col] = value
        mutations.append(r)
    mutations.extend([rows[:-1], rows + rows[:1]])
    r = copy.deepcopy(rows)
    target = next(x for x in r if x[7] == "RECONCILE")
    target[7] = "MISSING"
    mutations.append(r)
    for r in mutations:
        try:
            verify(r)
        except ValueError:
            continue
        raise AssertionError("accepted forged receipt")
    return len(mutations)


if __name__ == "__main__":
    rows = json.loads(Path(sys.argv[1]).read_bytes())
    print(json.dumps({"counts": verify(rows), "controls_rejected": controls(rows)}, sort_keys=True))
