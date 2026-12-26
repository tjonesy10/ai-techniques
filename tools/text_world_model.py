"""X101 candidate: learn from structured textual transitions, then inert plans."""
import argparse
import gzip
import json
import random
import time
from pathlib import Path

FIELDS = ("review", "check", "sign", "archive")
ARMS = ("latest", "table", "nearest", "symbolic", "versioned", "oracle")
PHASES = ("stable", "stale", "repair")


def world(seed):
    rng = random.Random(seed)
    required = rng.sample(range(5), 2)
    added = rng.choice([i for i in range(5) if i not in required])
    mapping = list(range(4))
    rng.shuffle(mapping)
    states = list(range(32))
    rng.shuffle(states)
    old = sum(1 << i for i in required)
    return old, old | (1 << added), mapping, states[:12], states[12:20], states[20:]


def observation(state, rev):
    pairs = [(f, "yes" if state & (1 << i) else "no") for i, f in enumerate(FIELDS)]
    if (state & 15).bit_count() % 2:
        return f"Revision {rev}; " + ", ".join(f"{k}={v}" for k, v in reversed(pairs))
    return f"r{rev} | " + " | ".join(f"{k}:{v}" for k, v in pairs)


def parse(s):
    if s.startswith("r"):
        parts = s.split(" | ")
        rev = int(parts[0][1:])
        values = dict(p.split(":") for p in parts[1:])
    else:
        header, fields = s.split("; ")
        rev = int(header.split()[1])
        values = dict(p.split("=") for p in fields.split(", "))
    if set(values) != set(FIELDS) or set(values.values()) - {"yes", "no"}:
        raise ValueError(s)
    return rev, sum(1 << i for i, k in enumerate(FIELDS) if values[k] == "yes")


def inspect(state):
    return "Clearance confirmed." if state & 16 else "Clearance denied."


def release(state, mask):
    return "Release accepted." if state & mask == mask else "Release blocked."


def demonstration(states, mask, rev):
    return [[observation(s, rev), inspect(s), release(s, mask)] for s in states]


def extract(log):
    result = []
    for obs, clearance, outcome in log:
        _, v = parse(obs)
        if clearance not in ("Clearance confirmed.", "Clearance denied.") or outcome not in ("Release accepted.", "Release blocked."):
            raise ValueError("bad text")
        result.append((v + (16 if clearance == "Clearance confirmed." else 0), int(outcome == "Release accepted.")))
    return result


def effect_logs(mapping):
    return [[chr(65 + a), observation(s, 0), observation(s | (1 << f), 0)]
            for a, f in enumerate(mapping) for s in (0, 15)]


def learn_effect(log):
    out = {}
    for action, pre, post in log:
        bef, aft = parse(pre)[1], parse(post)[1]
        if bef & ~aft:
            raise ValueError("nonmonotone effect")
        if aft != bef:
            out[action] = aft ^ bef
    if set(out.values()) != {1, 2, 4, 8}:
        raise ValueError("incomplete effect learning")
    return out


def candidates(rows):
    return [m for m in range(32) if all(int(s & m == m) == y for s, y in rows)]


def fit(arm, phase, old_log, repair_log, oracle_mask=None):
    old = extract(old_log)
    new = extract(repair_log) if phase == "repair" else []
    rows = new if phase == "repair" else old
    if arm == "latest" and phase == "repair":
        rows = old + new
    if arm in ("latest", "table", "nearest"):
        return {"rows": rows}
    if arm == "oracle":
        return {"masks": [oracle_mask]}
    masks = candidates(rows)
    if arm == "versioned" and phase == "repair" and masks:
        priors = candidates(old)
        if priors:
            d = {m: min((m ^ p).bit_count() for p in priors) for m in masks}
            masks = [m for m in masks if d[m] == min(d.values())]
    return {"masks": masks}


def predict(arm, model, s):
    if "masks" in model:
        ys = {int(s & m == m) for m in model["masks"]}
        return ys.pop() if len(ys) == 1 else -1
    rows = model["rows"]
    if arm == "table":
        ys = {y for t, y in rows if t == s}
        return ys.pop() if len(ys) == 1 else -1
    distance = lambda t: ((t ^ s) & (15 if arm == "latest" else 31)).bit_count()
    d = min(distance(t) for t, _ in rows)
    ys = [y for t, y in rows if distance(t) == d]
    return int(2 * sum(ys) > len(ys)) if 2 * sum(ys) != len(ys) else -1


def controller(arm, model, first_obs, effects, engine):
    _, visible = parse(first_obs)
    trace = []
    evaluations = 0
    def choose(hidden):
        nonlocal evaluations
        targets = sorted((s for s in range(16) if s & visible == visible),
                         key=lambda s: ((s ^ visible).bit_count(), s))
        for t in targets:
            pred = [predict(arm, model, t | h) for h in hidden]
            evaluations += len(pred)
            if all(x == 1 for x in pred):
                return t
        return None

    target = choose([0, 16])
    if target is None and arm != "latest":
        if choose([0]) is not None or choose([16]) is not None:
            result = engine("inspect")
            trace.append(["inspect", result])
            target = choose([16 if result == "Clearance confirmed." else 0])
    if target is not None:
        for a, b in sorted(effects.items()):
            if target & b and not visible & b:
                obs = engine(a)
                trace.append([a, obs])
                _, visible = parse(obs)
        trace.append(["release", engine("release")])
    return trace, evaluations


def rollout(arm, model, state, rev, mask, mapping, effects):
    current = state
    def engine(action):
        nonlocal current
        if action == "inspect":
            return inspect(current)
        if action == "release":
            return release(current, mask)
        current |= 1 << mapping[ord(action) - 65]
        return observation(current, rev)
    trace, evaluations = controller(arm, model, observation(state, rev), effects, engine)
    feasible = not(mask & 16) or bool(state & 16)
    attempted = bool(trace and trace[-1][0] == "release")
    released = attempted and trace[-1][1] == "Release accepted."
    invalid = attempted and not released
    correct = (released and feasible) or (not feasible and not attempted)
    minimum = ((mask & 15 & ~state).bit_count() + 1 + int(bool(mask & 16))) if feasible else int(bool(mask & 16))
    return {"initial": state, "trace": trace, "correct": correct, "released": released,
            "feasible": feasible, "invalid": invalid, "minimum": minimum,
            "evaluations": evaluations}


def run(out):
    receipt = {"worlds": []}
    times = {}
    for seed in range(10100, 10124):
        old, new, mapping, train, repair, test = world(seed)
        old_log, new_log = demonstration(train, old, 0), demonstration(repair, new, 1)
        elog = effect_logs(mapping)
        effects = learn_effect(elog)
        w = {"seed": seed, "old_log": old_log, "repair_log": new_log, "effects": elog,
             "results": {}}
        for phase in PHASES:
            active = old if phase == "stable" else new
            rev = int(phase != "stable")
            for arm in ARMS:
                start = time.perf_counter()
                model = fit(arm, phase, old_log, new_log, active if arm == "oracle" else None)
                pred = [predict(arm, model, s) for s in range(32)]
                rows = [rollout(arm, model, s, rev, active, mapping, effects) for s in test]
                key = f"{phase}/{arm}"
                times[key] = times.get(key, 0) + time.perf_counter() - start
                w["results"][key] = {"model": model, "model_bytes": len(json.dumps(model,separators=(",",":")).encode()),
                                     "predictions": pred, "rows": rows}
        receipt["worlds"].append(w)
    raw = json.dumps(receipt, sort_keys=True, separators=(",", ":")).encode()
    Path(out).write_bytes(gzip.compress(raw, mtime=0))
    return times


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", required=True)
    parser.add_argument("--timing", required=True)
    args = parser.parse_args()
    Path(args.timing).write_text(json.dumps(run(args.out), indent=2))
