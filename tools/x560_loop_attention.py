"""Registered synthetic recurrent attention trajectories; measure each arm."""
import argparse
import json
from pathlib import Path
import resource
import time

import numpy as np
from runtime.certified_loop_attention import execute

ARMS = ("exact", "frozen", "routed", "guarded")


def fixtures():
    for seed in (61560, 61561, 61562):
        for n in (512, 4096):
            rng = np.random.default_rng(seed)
            centers = rng.normal(size=(16, 32))
            ids = np.repeat(np.arange(16), n // 16)
            keys = centers[ids] + rng.normal(scale=.15, size=(n, 32))
            values = np.eye(4)[ids % 4]
            perm = rng.permutation(n)
            q0 = rng.normal(size=32)
            direction = rng.normal(size=32)
            direction /= np.linalg.norm(direction)
            for layout, index in (("clustered", np.arange(n)), ("shuffled", perm)):
                for drift in (.01, .15, 1.):
                    name = f"{seed}:{n}:{layout}:{drift}"
                    queries = [q0 + drift * i * np.sqrt(32) * direction for i in range(16)]
                    yield name, keys[index], values[index], queries


def run(out, reverse):
    begin = time.process_time()
    cases = list(fixtures())
    fixture_cpu = time.process_time() - begin
    trace = {}
    metrics = {}
    for arm in ARMS:
        start, wall = time.process_time(), time.perf_counter()
        for name, k, v, q in reversed(cases) if reverse else cases:
            trace.setdefault(name, {})[arm] = execute(k, v, q, arm)
        metrics[arm] = {"cpu": time.process_time() - start, "wall": time.perf_counter() - wall}
    for arm in ARMS:
        rows = [(row, case["exact"][i]) for case in trace.values() for i, row in enumerate(case[arm])]
        metrics[arm].update({"correct": sum(a["decision"] == b["decision"] for a, b in rows),
                             "fallback": sum(a["fallback"] for a, _ in rows),
                             "row_visits": sum(a["row_visits"] for a, _ in rows),
                             "summary_bytes": sum(a["summary_bytes"] for a, _ in rows)})
        metrics[arm]["cpu_per_correct"] = metrics[arm]["cpu"] / max(1, metrics[arm]["correct"])
    result = {"metrics": metrics, "fixture_cpu": fixture_cpu,
              "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
              "trace": trace}
    Path(out).write_text(json.dumps(result, sort_keys=True, separators=(",", ":")))
    print(json.dumps({k: v for k, v in result.items() if k != "trace"}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("out")
    parser.add_argument("--reverse", action="store_true")
    args = parser.parse_args()
    run(args.out, args.reverse)
