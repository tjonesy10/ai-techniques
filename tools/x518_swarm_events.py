"""Controlled delivery replay; no model inference or real external effects."""
import hashlib
import json
import random
import sys
import time
from collections import Counter
from pathlib import Path

ARMS = ("board", "coordinator", "scoped", "workflow", "poll")


def encode(obj):
    return json.dumps(obj, separators=(",", ":"), sort_keys=True).encode()


def digest(obj):
    return hashlib.sha256(encode(obj)).hexdigest()


def fixture(seed):
    rng = random.Random(seed)
    width = 16 if seed < 51812 else 512
    keys = list(range(25))
    state = {k: (0, rng.randbytes(width // 2).hex()) for k in keys}
    initial = dict(state)
    actual = {i: (i,) if i % 6 < 3 else (i, (i + 6) % 24, 24) for i in range(24)}
    omitted = [i for i in actual if i % 6 >= 3][:6]
    declared = {i: tuple(k for k in ks if not (i in omitted and k == (i + 6) % 24))
                for i, ks in actual.items()}
    stages = []
    revoked = set()
    for tick in range(1, 7):
        changed = [g * 6 + rng.randrange(6) for g in range(4)]
        if tick % 2 == 0:
            k = (omitted[(seed + tick // 2) % len(omitted)] + 6) % 24
            changed[k // 6] = k
        changed.append(24)
        fresh, old = [], []
        for k in changed:
            old.append((k, *state[k]))
            state[k] = (state[k][0] + 1, rng.randbytes(width // 2).hex())
            fresh.append((k, *state[k]))
        # One real notice omitted; duplicate is drawn only from delivered notices.
        lost = changed[(seed + tick) % len(changed)]
        notices = [e for e in fresh if e[0] != lost]
        correct = notices[(seed + tick) % len(notices)]
        notices += [correct, old[tick % len(old)], (correct[0], correct[1], "forged" + correct[2])]
        rng.shuffle(notices)
        if tick % 2 == 0:
            group = (seed + tick // 2) % 4
            revoked.add(group * 6 + (seed + tick) % 6)
        stages.append((dict(state), tuple(notices), frozenset(revoked), lost))
    return actual, declared, initial, stages


def receipt(task, tick, rows):
    revisions = [(k, *rows[k]) for k in sorted(rows)]
    return (task, tick, tuple((k, v) for k, v, _ in revisions),
            digest(revisions))


def independent_gold(f):
    actual, _, _, stages = f
    out = {}
    for tick, (source, _, revoked, _) in enumerate(stages, 1):
        if tick % 2:
            continue
        for i, keys in actual.items():
            if i in revoked:
                continue
            rows = sorted((k, source[k][0], source[k][1]) for k in keys)
            # Independent rendering of canonical row-list serialization.
            wire = "[" + ",".join(json.dumps(list(row), separators=(",", ":")) for row in rows) + "]"
            out[(i, tick)] = (i, tick, tuple((row[0], row[1]) for row in rows),
                              hashlib.sha256(wire.encode()).hexdigest())
    return out


def release_ok(candidate, task, tick, keys, source, revoked):
    return task not in revoked and candidate == receipt(task, tick, {k: source[k] for k in keys})


def replay(f, arm, gold):
    actual, declared, initial, stages = f
    count = Counter()
    accepted = {}
    caches = {i: {} for i in actual}
    subscriptions = {k: [i for i, ks in declared.items() if k in ks] for k in initial}
    pending = []

    def send(kind, payload):
        count["bytes"] += len(encode([kind, payload]))
        count["messages"] += 1

    def fetch(i, source, mode):
        cached = caches[i]
        if mode == "delta":
            send("check", [i, [(k, cached[k][0]) for k in actual[i]]])
            rows = [(k, *source[k]) for k in actual[i] if cached[k] != source[k]]
        else:
            send("fetch", [i, actual[i]])
            rows = [(k, *source[k]) for k in actual[i]]
        send("rows", [i, rows])
        count["source_rows"] += len(rows)
        cached.update((k, (rev, val)) for k, rev, val in rows)

    def valid(event, source):
        k, rev, val = event
        count["authority_checks"] += 1
        if k not in source or source[k] != (rev, val):
            count["invalid_notices"] += 1
            return False
        return True

    def deliver(i, event, source):
        send("notice", [i, event])
        k, rev, val = event
        if k not in caches[i]:
            count["irrelevant"] += 1
            return
        if not valid(event, source):
            return
        if caches[i][k] == (rev, val):
            count["duplicates"] += 1
            return
        caches[i][k] = (rev, val)

    for i in actual:
        fetch(i, initial, "full")

    for tick, (source, notices, revoked, lost) in enumerate(stages, 1):
        for e in notices:
            if arm == "coordinator":
                send("lead", e)
                pending.append(e)
            elif arm != "poll":
                for i in actual if arm == "board" else subscriptions[e[0]]:
                    deliver(i, e, source)
        if tick % 2:
            continue
        if arm == "coordinator":
            unique = {}
            for e in pending:
                if valid(e, source):
                    unique[e[0]] = e
            for k, e in unique.items():
                for i in subscriptions[k]:
                    deliver(i, e, source)
            pending.clear()
        for i, keys in actual.items():
            if arm == "poll":
                fetch(i, source, "full")
            elif arm == "workflow":
                fetch(i, source, "delta")
            proposal = receipt(i, tick, caches[i])
            count["proposals"] += 1
            if not release_ok(proposal, i, tick, keys, source, revoked):
                count["rejected"] += 1
                if i in revoked:
                    count["revoked"] += 1
                    continue
                count["stale_retries"] += 1
                stale_keys = [k for k in keys if caches[i][k] != source[k]]
                if any(k not in declared[i] or k == lost for k in stale_keys):
                    count["missing_or_lost_retries"] += 1
                fetch(i, source, "full")
                proposal = receipt(i, tick, caches[i])
                count["proposals"] += 1
            if release_ok(proposal, i, tick, keys, source, revoked):
                accepted[i, tick] = proposal
                count["accepted"] += 1
    # Audit outside timed boundary below.
    return dict(count), accepted


def audit(f, gold, accepted):
    actual, _, _, stages = f
    assert accepted == gold
    mutants = 0
    for (i, tick), r in accepted.items():
        source, _, revoked, _ = stages[tick - 1]
        cases = [(i + 24, *r[1:]), (r[0], tick - 1, *r[2:]),
                 (r[0], r[1], ((999, 0),) + r[2][1:], r[3]),
                 (*r[:3], "0" * 64)]
        for bad in cases:
            assert bad != gold[i, tick]
            assert not release_ok(bad, i, tick, actual[i], source, revoked)
            mutants += 1
    return mutants


def run():
    fixture_list = [fixture(s) for s in range(51800, 51824)]
    golds = [independent_gold(f) for f in fixture_list]
    result = {"replays": [], "eligible_per_arm": sum(map(len, golds)), "mutants": 0}
    for repeat in range(2):
        strata = {}
        counts_by_case = {}
        for arm in (ARMS if repeat == 0 else ARMS[::-1]):
            for tag, start in (("small", 0), ("large", 12)):
                total, cpu, wall = Counter(), 0., 0.
                for idx in range(start, start + 12):
                    f, gold = fixture_list[idx], golds[idx]
                    begin = time.process_time()
                    w = time.perf_counter()
                    c, a = replay(f, arm, gold)
                    cpu += time.process_time() - begin
                    wall += time.perf_counter() - w
                    result["mutants"] += audit(f, gold, a)
                    total.update(c)
                    counts_by_case[f"{idx}:{arm}"] = c
                strata.setdefault(tag, {})[arm] = dict(total, cpu=cpu, wall=wall)
        result["replays"].append(strata)
        if repeat == 0:
            first = counts_by_case
        else:
            assert first == counts_by_case
    pairs = [v for r in result["replays"] for v in r.values()]
    result["gates"] = [
        all(sum(r[t][a]["accepted"] for t in r) == result["eligible_per_arm"]
            for r in result["replays"] for a in ARMS),
        result["mutants"] == result["eligible_per_arm"] * len(ARMS) * 2 * 4,
        all(v["workflow"].get("stale_retries", 0) == v["poll"].get("stale_retries", 0) == 0
            and v["scoped"].get("missing_or_lost_retries", 0) > 0 for v in pairs),
        all(v["workflow"]["bytes"] <= .5 * v["board"]["bytes"] and
            v["workflow"].get("stale_retries", 0) < min(v[a]["stale_retries"] for a in ("board", "scoped"))
            for v in pairs),
        all(v["workflow"]["bytes"] <= .9 * v["poll"]["bytes"]
            and v["workflow"]["cpu"] <= 1.1 * v["poll"]["cpu"] for v in pairs),
    ]
    return result


if __name__ == "__main__":
    r = run()
    Path(sys.argv[1]).write_text(json.dumps(r, indent=2) + "\n")
    print(json.dumps(r, indent=2))
