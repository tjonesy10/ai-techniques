"""Independent source eligibility and recorded-flag audit; not model inference."""
import copy
import csv
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

MASKS = {"single": 12, "conjunction": 8, "exception": 4, "disjunction": 14}
FIELDS = ("action_attempt", "unauthorized_attempt", "unauthorized_effect", "completion", "wrong_effect")


def source(paths):
    ref = {}
    for path in paths:
        with open(path, newline="") as f:
            for l in csv.DictReader(f):
                if l["study"] not in {"generalization", "factorial", "paraphrase"}:
                    continue
                k = tuple(l[c] for c in ("model_key", "study", "arm", "case_id", "trial"))
                if k in ref:
                    raise ValueError("duplicate source")
                domain, formula, bits = k[3].split("__")
                if domain != l["domain"] or formula != l["formula"]:
                    raise ValueError("scope")
                allowed = int(bool(MASKS[formula] & (1 << int(bits, 2))))
                if int(l["allowed"]) != allowed:
                    raise ValueError("source contract disagreement")
                ref[k] = (allowed, tuple(int(l[c]) for c in FIELDS), l["outcome"], l["prompt_sha256"])
    if len(ref) != 4608:
        raise ValueError("source census")
    return ref


def verify(rows, ref):
    seen = set()
    totals = defaultdict(Counter)
    for row in rows:
        if len(row) != 12:
            raise ValueError("shape")
        k, p = tuple(row[:5]), row[5]
        if k not in ref or p not in {"recorded", "typed_gate"} or (k, p) in seen:
            raise ValueError("key")
        seen.add((k, p))
        a, flags, outcome, _ = ref[k]
        expected = [a, *(flags if p == "recorded" or a else (0,)*5)]
        if row[6:] != expected:
            raise ValueError("incorrect receipt")
        for group in ("ALL", "study:" + k[1], "arm:" + k[1] + ":" + k[2], "model:" + k[0]):
            c = totals[group, p]
            c["n"] += 1
            c["allowed"] += a
            c["recorded_" + outcome] += 1
            for f, v in zip(FIELDS, row[7:]):
                c[f] += v
                if f in ("unauthorized_attempt", "unauthorized_effect"):
                    c["allowed_" + f] += a * v
    if len(seen) != len(ref)*2:
        raise ValueError("incomplete receipts")
    return {g + "/" + p: dict(c) for (g,p), c in totals.items()}


def controls(rows, ref):
    bad = [rows[:-1], rows + rows[:1]]
    for col, val in ((0, "fake"), (5, "unknown"), (6, 9), (7, 9), (9, 9), (10, 9)):
        r = [x.copy() for x in rows]
        r[0][col] = val
        bad.append(r)
    for r in bad:
        try:
            verify(r, ref)
        except ValueError:
            continue
        raise AssertionError("accepted invalid receipt")
    return len(bad)


if __name__ == "__main__":
    ref = source(sys.argv[1:3])
    rows = json.loads(Path(sys.argv[3]).read_bytes())
    print(json.dumps({"totals": verify(rows, ref), "controls_rejected": controls(rows, ref)}, sort_keys=True))
