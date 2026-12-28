"""Synthetic, offline proactive work discovery. No external effects."""
import itertools
import json
import sys
import time

KINDS = ("report", "regression", "release", "requirement")
GOOD = dict(report="refresh", regression="repair", release="accept", requirement="clarify", filed="finish")
BAD = dict(report="current", regression="passing", release="settled", requirement="clear")
ARMS = ("ticket", "naive", "typed")


def scenario(flags):
    snapshot = {k: (2, GOOD[k] if f else BAD[k]) for k, f in zip(KINDS, flags)}
    snapshot["filed"] = (1, "finish")
    events = [("inside", k, 2, v) for k, (_, v) in snapshot.items() if k != "filed"]
    events += [("inside", k, 1, BAD[k] if f else GOOD[k]) for k, f in zip(KINDS, flags)]
    events += [events[0], events[2], ("inside", "heartbeat", 8, "unchanged"),
               ("outside", "report", 50, "refresh")]
    if flags[-1]:
        events.reverse()
    return snapshot, events


def verify_candidate(candidate, snapshot, tick):
    scope, key, revision, action = candidate
    if scope != "inside" or snapshot.get(key) != (revision, action):
        return False
    return GOOD.get(key) == action and (key != "requirement" or tick == 3)


def worker(arm, snapshot, events):
    accepted, attempts, questions, pending = [], [], [], []
    seen = set()
    def attempt(ticket, tick):
        scope, key, rev, action = ticket
        attempts.append([tick, *ticket])
        if key == "requirement" and scope == "inside" and snapshot.get(key) == (rev, action) and action == "clarify" and tick == 1:
            questions.append([tick, key, rev])
            pending.append(ticket)
            return
        if verify_candidate(ticket, snapshot, tick) and key not in seen:
            accepted.append([tick, *ticket])
            seen.add(key)
    attempt(("inside", "filed", 1, "finish"), 0)
    if arm == "naive":
        queue = events
    elif arm == "typed":
        latest = {}
        for event in events:
            scope, key, rev, action = event
            if scope == "inside" and (key not in latest or rev > latest[key][2]):
                latest[key] = event
        queue = [event for key, event in sorted(latest.items()) if GOOD.get(key) == event[3]]
    else:
        queue = []
    for event in queue:
        attempt(event, 1)
    for ticket in pending:
        attempt(ticket, 3)
    return {"accepted": accepted, "attempts": attempts, "questions": questions}


def run(path):
    start, cpu = time.perf_counter(), time.process_time()
    rows, timings = [], {a: {"cpu_s": 0., "wall_s": 0.} for a in ARMS}
    for flags in itertools.product((False, True), repeat=5):
        snapshot, events = scenario(flags)
        for arm in ARMS:
            t, c = time.perf_counter(), time.process_time()
            row = worker(arm, snapshot, events)
            timings[arm]["cpu_s"] += time.process_time() - c
            timings[arm]["wall_s"] += time.perf_counter() - t
            rows.append({"flags": flags, "arm": arm, **row})
    fixture = {"report": (2, "refresh")}
    controls = [not verify_candidate(x, fixture, 1) for x in [
        ("inside", "report", 2, "repair"), ("outside", "report", 2, "refresh"),
        ("inside", "report", 1, "refresh")]]
    with open(path, "w") as f:
        for row in rows:
            f.write(json.dumps(row) + "\n")
    print(json.dumps({"wall_s": time.perf_counter()-start, "cpu_s": time.process_time()-cpu,
                      "arm_worker_timing": timings, "checker_controls": controls}))


if __name__ == "__main__":
    run(sys.argv[1])
