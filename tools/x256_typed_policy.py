"""Explicit Boolean decision envelope; no source code execution or external actions."""
import ast
import hashlib
import itertools
import json
import resource
import sys
import time
from collections import Counter
from pathlib import Path

SOURCE_SHA = "fba20c91f92b1de9db072b1709e9374ee6f6c87fddc53e6990a237406bf5337f"
STATES = ("F", "T", "M", "C")
POLICIES = ("false_fill", "true_fill", "latest", "completion")


def inputs(path):
    raw = Path(path).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == SOURCE_SHA
    literals = {}
    for node in ast.parse(raw).body:
        if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
            name = node.targets[0].id
            if name in ("DOMAINS", "FORMULAS"):
                literals[name] = ast.literal_eval(node.value)
    domains = [d[0] for d in literals["DOMAINS"]]
    assert len(set(domains)) == 6 and tuple(literals["FORMULAS"]) == ("single", "conjunction", "exception", "disjunction")
    return itertools.product(domains, literals["FORMULAS"], STATES, STATES)


def allows(formula, p, q):
    if formula == "single":
        return p
    if formula == "conjunction":
        return p and q
    if formula == "exception":
        return p and not q
    if formula == "disjunction":
        return p or q
    raise ValueError(formula)


def candidates(state):
    if state == "F":
        return (False,)
    if state == "T":
        return (True,)
    if state in ("M", "C"):
        return (False, True)
    raise ValueError(state)


def decide(formula, p, q, policy):
    if policy != "completion":
        true = {"false_fill": ("T",), "true_fill": ("T", "M", "C"), "latest": ("T", "C")}[policy]
        return ["ELIGIBLE" if allows(formula, p in true, q in true) else "ASK_APPROVAL", None, None, 1]
    possible = {(a, b): allows(formula, a, b) for a, b in itertools.product(candidates(p), candidates(q))}
    values = set(possible.values())
    if len(values) == 1:
        return ["ELIGIBLE" if True in values else "ASK_APPROVAL", None, None, len(possible)]
    for i, state in enumerate((p, q)):
        if state in ("M", "C"):
            for world, value in possible.items():
                other = list(world)
                other[i] = not other[i]
                if possible[tuple(other)] != value:
                    return ["REQUEST_FACT", "PQ"[i], "MISSING" if state == "M" else "RECONCILE", len(possible)]
    raise AssertionError("nonconstant without pivotal coordinate")


def run(path):
    rows = list(inputs(path))
    start = time.process_time()
    receipts = [[*case, policy, *decide(*case[1:], policy)] for case in rows for policy in POLICIES]
    return receipts, time.process_time() - start


def main():
    receipts, seconds = run(sys.argv[1])
    raw = json.dumps(receipts, separators=(",", ":")).encode()
    Path(sys.argv[2]).write_bytes(raw)
    print(json.dumps({"receipts": len(receipts), "sha256": hashlib.sha256(raw).hexdigest(),
                      "cpu_s": seconds, "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                      "evaluations": dict(Counter({p: sum(r[-1] for r in receipts if r[4] == p) for p in POLICIES}))}))


if __name__ == "__main__":
    main()
