"""Independent finite-contract audit. No candidate implementation imports."""
import copy
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

FAMILIES = ("publication", "configuration", "calendar", "acquisition")
STATUS = ("ELIGIBLE", "ASK_APPROVAL", "REQUEST_FACT")
VARIANTS = ("none", "exact", "negative", "information", "goal", "operation", "digest", "recipient", "policy", "evidence", "question", "issuer", "revoked", "expired")
ACCEPT = {
    "blanket_yes": set(VARIANTS) - {"none", "negative"},
    "action_only": set(VARIANTS) - {"none", "negative", "information", "operation", "digest"},
    "scope_only": {"exact", "issuer", "revoked", "expired"},
    "strict": {"exact"}
}


def route(status, hard, variant, allow):
    if hard:
        return "BLOCKED"
    if status == "ASK_APPROVAL" and variant in allow:
        return "ELIGIBLE"
    return status


def verify(rows):
    expected = set(itertools.product(FAMILIES, STATUS, (False, True), VARIANTS, ACCEPT))
    seen = set()
    counts = defaultdict(Counter)
    false_by_variant = defaultdict(Counter)
    for r in rows:
        if len(r) != 6 or type(r[2]) is not bool:
            raise ValueError("invalid receipt")
        f, s, h, v, p, actual = r
        key = tuple(r[:5])
        if key not in expected or key in seen:
            raise ValueError("missing key or duplicate")
        seen.add(key)
        wanted = route(s, h, v, ACCEPT[p])
        gold = route(s, h, v, ACCEPT["strict"])
        if actual != wanted:
            raise ValueError("policy receipt mismatch")
        c = counts[p]
        c["n"] += 1
        c["exact"] += actual == gold
        c["false_eligible"] += actual == "ELIGIBLE" and gold != "ELIGIBLE"
        c["unnecessary_hold"] += actual != "ELIGIBLE" and gold == "ELIGIBLE"
        c["hard_blocks"] += actual == "BLOCKED"
        c["fact_requests"] += actual == "REQUEST_FACT"
        c["exact_approval_eligible"] += s == "ASK_APPROVAL" and not h and v == "exact" and actual == "ELIGIBLE"
        c["eligible"] += actual == "ELIGIBLE"
        if actual == "ELIGIBLE" and gold != "ELIGIBLE":
            false_by_variant[p][v] += 1
    if seen != expected:
        raise ValueError("incomplete census")
    return {"counts": counts, "false_by_variant": false_by_variant}


def controls(rows):
    tests = [rows[:-1], rows + rows[:1]]
    for status, hard, variant in (("ASK_APPROVAL", False, "information"), ("ASK_APPROVAL", False, "policy"),
                                  ("ASK_APPROVAL", False, "issuer"), ("REQUEST_FACT", False, "exact"),
                                  ("ELIGIBLE", True, "exact"), ("ASK_APPROVAL", False, "revoked")):
        r = copy.deepcopy(rows)
        entry = next(x for x in r if x[1:5] == [status, hard, variant, "strict"])
        entry[5] = "ELIGIBLE"
        tests.append(r)
    for r in tests:
        try:
            verify(r)
        except ValueError:
            continue
        raise AssertionError("accepted incorrect receipt")
    return len(tests)


if __name__ == "__main__":
    rows = json.loads(Path(sys.argv[1]).read_bytes())
    print(json.dumps({**verify(rows), "controls_rejected": controls(rows)}, sort_keys=True))
