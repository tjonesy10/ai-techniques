"""Bounded demonstration-to-program synthesis; no external executable is loaded."""
import argparse
from collections import Counter, defaultdict
import hashlib
from itertools import product
import json
from pathlib import Path
import re
import resource
import time

GROUPS = {"BillingCode", "ShippingCode", "FilePath", "Product", "Separator", "Word", "Number"}
FEATURES = {"Casing", "Concatenation", "Substring"}
PATTERNS = {"letters": r"[A-Za-z]+", "digits": r"[0-9]+",
            "alnum": r"[A-Za-z0-9]+", "nonspace": r"\S+",
            "upper": r"[A-Z]+", "lower": r"[a-z]+", "punct": r"[^A-Za-z0-9\s]+"}
ARMS = ("constant", "single", "composed", "agreement")


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode()).hexdigest()


def boundary(s, p):
    kind, n, edge = p
    if kind == "abs":
        k = n if n >= 0 else len(s) + n + 1
        return k if 0 <= k <= len(s) else None
    matches = list(re.finditer(PATTERNS[kind], s))
    try:
        m = matches[n]
    except IndexError:
        return None
    return m.start() if edge == 0 else m.end()


def atom_value(a, row):
    if a[0] == "lit":
        return a[1]
    _, col, start, end, case = a
    if col >= len(row):
        return None
    s = row[col]
    left, right = boundary(s, start), boundary(s, end)
    if left is None or right is None or left > right:
        return None
    v = s[left:right]
    return {"id": lambda x: x, "upper": str.upper, "lower": str.lower}[case](v)


def execute(program, row):
    if program is None:
        return None
    parts = [atom_value(a, row) for a in program]
    return None if None in parts else "".join(parts)


def position_cost(p):
    kind, n, edge = p
    if kind == "abs":
        return (0 if n in (0, -1) else 2 + abs(n) / 32)
    return 1 + min(abs(n), abs(n + 1)) / 16


def rank_atom(a):
    if a[0] == "lit":
        return 3 + len(a[1])
    _, col, start, end, case = a
    return 1 + position_cost(start) + position_cost(end) + (case != "id") + col / 100


def rank(program):
    return (sum(map(rank_atom, program)), len(program), repr(program))


def candidates(demos):
    inputs, outputs = zip(*demos)
    pool = defaultdict(list)
    # Only demonstrate-observed boundaries; never access a held-out output or input.
    def offer(a, values):
        if not any(values) or not all(v in y for v, y in zip(values, outputs)):
            return
        key = tuple(values)
        pool[key].append(a)
    for col in range(min(map(len, inputs))):
        strings = [r[col] for r in inputs]
        n = min(map(len, strings))
        positions = [("abs", i, 0) for i in range(min(n, 24) + 1)]
        positions += [("abs", -i-1, 0) for i in range(min(n, 24)+1)]
        positions += [(p, i, side) for p in PATTERNS for i in range(-4, 4) for side in (0, 1)]
        valid = [(p, tuple(boundary(s, p) for s in strings)) for p in positions]
        valid = [(p, vals) for p, vals in valid if None not in vals]
        # Preserve different generalization hypotheses but limit equivalent demo positions.
        groups = defaultdict(list)
        for p, v in valid:
            groups[v].append(p)
        valid = [(p, v) for v, ps in groups.items()
                 for p in sorted(ps, key=lambda p: (position_cost(p), repr(p)))[:4]]
        for (left, ls), (right, rs) in product(valid, repeat=2):
            if any(l > r for l, r in zip(ls, rs)) or ls == rs:
                continue
            values = tuple(s[l:r] for s, l, r in zip(strings, ls, rs))
            for case, f in (("id", lambda s:s), ("upper", str.upper), ("lower", str.lower)):
                offer(("slice", col, left, right, case), tuple(map(f, values)))
    first = outputs[0]
    for i in range(len(first)):
        for k in range(1, min(8, len(first)-i)+1):
            v = first[i:i+k]
            offer(("lit", v), (v,) * len(outputs))
    # Up to eight distinct symbolic representations per demonstration-equivalence group.
    return [(v, a) for v, atoms in pool.items()
            for a in sorted(set(atoms), key=lambda a: (rank_atom(a), repr(a)))[:8]]


def synthesize(demos):
    if not demos or any(len(y) > 128 for _, y in demos):
        return [], []
    ends = tuple(len(y) for _, y in demos)
    if ends == (0,) * len(demos):
        return [()], [()]
    atoms = candidates(demos)
    single = sorted([(a,) for v, a in atoms if tuple(map(len, v)) == ends], key=rank)
    start = (0,) * len(ends)
    band = {start: [()]}
    complete = []
    for _ in range(4):
        nxt = defaultdict(list)
        for offsets, paths in band.items():
            if offsets == ends:
                complete.extend(paths)
                continue
            for vals, a in atoms:
                if not all(y.startswith(v, i) for (_, y), v, i in zip(demos, vals, offsets)):
                    continue
                target = tuple(i+len(v) for i,v in zip(offsets, vals))
                for p in paths:
                    nxt[target].append(p+(a,))
                if len(nxt[target]) > 256:
                    nxt[target] = sorted(set(nxt[target]), key=rank)[:32]
        band = {k: sorted(set(v), key=rank)[:32] for k,v in nxt.items()}
    complete.extend(band.get(ends, []))
    composed = sorted(set(complete), key=rank)[:32]
    assert all(execute(p, x) == y for p in composed for x,y in demos)
    return single[:32], composed


def eligible(root, cohort):
    for meta in sorted((root / "Transformation.Text").glob("*/meta.json")):
        group = meta.parent.name.split(".")[0]
        m = json.loads(meta.read_text())
        if (group in GROUPS and (group == "BillingCode") == (cohort == "dev")
                and m.get("Synthetic") is True and m["Features"] and set(m["Features"]) <= FEATURES):
            yield meta.parent


def split(examples):
    rows = [(tuple(e["Input"]), e["Output"]) for e in examples]
    if not all(isinstance(y, str) and all(isinstance(x,str) for x in r) for r,y in rows):
        return None
    unique = sorted(set(r for r,y in rows), key=lambda x: (digest(x), x))
    if not 4 <= len(unique) <= 128 or any(not r or len(r)>4 or any(len(x)>128 for x in r) for r in unique):
        return None
    demo_inputs = set(unique[:3])
    demos = [next((r,y) for r,y in rows if r == x) for x in unique[:3]]
    test = [(r,y) for r,y in rows if r not in demo_inputs]
    return demos, test, len(rows) - len(test) - len(demos)


def score(root, cohort, receipts):
    t = time.process_time()
    results, totals, groups = [], Counter(), defaultdict(Counter)
    for path in eligible(root, cohort):
        spec = json.loads((path/"spec.json").read_text())
        s = split(spec["Examples"])
        group = path.name.split(".")[0]
        if s is None:
            totals["excluded_tasks"] += 1
            results.append({"task": path.name, "excluded": True})
            continue
        demos, test, dropped = s
        single, composed = synthesize(demos)
        programs = {"single": single[:1], "composed": composed[:1], "agreement": composed[:8]}
        out = {arm: [] for arm in ARMS}
        for x,y in test:
            out["constant"].append(demos[0][1])
            for arm, ps in programs.items():
                values = [execute(p,x) for p in ps]
                out[arm].append(values[0] if values and None not in values and len(set(values)) == 1 and (arm != "agreement" or len(values)>=2) else None)
        count = Counter(tasks=1, rows=len(test), duplicate_demo_rows=dropped,
                        fitted_single=bool(single), fitted_composed=bool(composed))
        for arm, predictions in out.items():
            count[arm+"_correct"] = sum(p == y for p,(_,y) in zip(predictions,test))
            count[arm+"_held"] = predictions.count(None)
            count[arm+"_wrong"] = len(test)-count[arm+"_held"]-count[arm+"_correct"]
            count[arm+"_task_exact"] = int(count[arm+"_correct"] == len(test))
        totals.update(count)
        groups[group].update(count)
        results.append({"task":path.name, "demo_sha": digest(demos), "test_input_sha": digest([x for x,y in test]),
                        "programs": programs, "predictions": out})
    receipts.write_text(json.dumps(results, ensure_ascii=False, sort_keys=True))
    return {"cohort":cohort, "counts":dict(totals), "groups":dict(groups),
            "receipt_sha256":digest(results), "cpu_s":time.process_time()-t,
            "rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root", type=Path)
    p.add_argument("cohort", choices=("dev","test"))
    p.add_argument("receipts", type=Path)
    a = p.parse_args()
    print(json.dumps(score(a.root,a.cohort,a.receipts), sort_keys=True, indent=2))
