"""Development-only affine world-state specialists and cross-chart relays."""
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np

ARMS = ("raw", "aligned", "typed", "reset", "mismatched", "exact")
PAIRS = ((0, 2), (0, 3), (1, 2), (1, 3))
STATES = np.arange(64)
BITS = ((STATES[:, None] >> np.arange(6)) & 1) * 2.0 - 1.0


def transition(op, state):
    if op < 2:
        return state ^ (1 << op)
    return (((state << 1) | (state >> 5)) & 63) ^ (1 << (op + 2))


def oracle(op, state):
    bits = [int(b) for b in f"{state:06b}"[::-1]]
    if op >= 2:
        bits = bits[-1:] + bits[:-1]
        bit = op + 2
    else:
        bit = op
    bits[bit] = 1 - bits[bit]
    return int("".join(str(b) for b in reversed(bits)), 2)


def augment(x):
    return np.concatenate((x, np.ones((*x.shape[:-1], 1))), axis=-1)


def fit(x, y):
    return np.linalg.lstsq(augment(x), y, rcond=None)[0]


def apply(x, weights):
    return x @ weights[:-1] + weights[-1]


def decode(x, chart):
    return int(np.argmin(np.sum((chart - x) ** 2, axis=1)))


def fixture(seed):
    rng = np.random.default_rng(seed)
    perm = rng.permutation(64)
    training, anchors, starts = perm[:20], perm[20:32], perm[32:]
    # Fixed independently chosen chart for each fitted specialist.
    charts = []
    for _ in range(4):
        q, _ = np.linalg.qr(rng.normal(size=(6, 6)))
        chart = BITS @ q
        charts.append(np.tanh(chart) if seed >= 51906 else chart)
    return rng, training, anchors, starts, charts


def train(seed):
    rng, training, anchors, starts, charts = fixture(seed)
    start = time.process_time()
    weights = [fit(chart[training], chart[[transition(op, int(s)) for s in training]])
               for op, chart in enumerate(charts)]
    common_fit = time.process_time() - start
    start = time.process_time()
    aligned = {(a, b): fit(charts[a][anchors], charts[b][anchors])
               for pair in PAIRS for a, b in (pair, pair[::-1])}
    aligned_fit = time.process_time() - start
    start = time.process_time()
    mismatched = {(a, b): fit(charts[a][anchors], charts[b][rng.permutation(anchors)])
                  for pair in PAIRS for a, b in (pair, pair[::-1])}
    mismatched_fit = time.process_time() - start
    standalone = [decode(apply(chart[s], weights[op]), chart) == oracle(op, int(s))
                  for op, chart in enumerate(charts) for s in starts]
    return (starts, charts, weights, aligned, mismatched,
            {"raw": common_fit, "typed": common_fit, "reset": common_fit,
             "aligned": common_fit + aligned_fit, "mismatched": common_fit + mismatched_fit,
             "exact": 0.0}, sum(standalone))


def one_trace(arm, state, pair, depth, charts, weights, aligned, mismatched):
    op = pair[0]
    latent = charts[op][state] if arm != "exact" else None
    out = []
    for step in range(depth):
        op = pair[step % 2]
        if arm == "exact":
            state = transition(op, state)
        else:
            latent = apply(latent, weights[op])
            state = decode(latent, charts[op])
        out.append(state)
        if step == depth - 1 or arm == "exact":
            continue
        nxt = pair[(step + 1) % 2]
        if arm == "aligned":
            latent = apply(latent, aligned[op, nxt])
        elif arm == "mismatched":
            latent = apply(latent, mismatched[op, nxt])
        elif arm == "typed":
            latent = charts[nxt][state]
        elif arm == "reset":
            latent = charts[nxt][0]
    return out


def run_arm(arm, seed, trained):
    starts, charts, weights, aligned, mismatched, fits, standalone = trained
    counts = dict(traces=0, final=0, every=0, stages=0, correct_stages=0,
                  all_four=0, all_four_total=0, valid_stage_mutants=0,
                  wrong_stage_single_bit_repairs=0, independent_transitions=0)
    first_wrong = {}
    hash_ = hashlib.sha256()
    t0 = time.process_time()
    # Timed execution and exact verification, audit mutation loop outside.
    audit = []
    for s in starts:
        joint = True
        for pair in PAIRS:
            for depth in (2, 8):
                old = int(s)
                trace = one_trace(arm, old, pair, depth, charts, weights, aligned, mismatched)
                gold = []
                for i, predicted in enumerate(trace):
                    op = pair[i % 2]
                    expected = oracle(op, old)
                    assert expected == transition(op, old)
                    gold.append(expected)
                    audit.append((old, op, predicted, expected))
                    old = expected
                is_every = trace == gold
                counts["traces"] += 1
                counts["final"] += trace[-1] == gold[-1]
                counts["every"] += is_every
                counts["stages"] += depth
                counts["correct_stages"] += sum(a == b for a, b in zip(trace, gold))
                if depth == 2:
                    joint &= is_every
                bad = next((i for i, (a, b) in enumerate(zip(trace, gold)) if a != b), None)
                if bad is not None:
                    first_wrong[str(bad + 1)] = first_wrong.get(str(bad + 1), 0) + 1
                hash_.update(bytes((int(s), *pair, depth, *trace)))
        counts["all_four"] += joint
        counts["all_four_total"] += 1
    cpu = time.process_time() - t0
    for old, op, pred, expected in audit:
        counts["independent_transitions"] += 1
        # An invalid proposal's one-bit edit may repair it; don't label repairs as mutations.
        mutated = pred ^ 1
        if pred == expected:
            assert oracle(op, old) != mutated
            counts["valid_stage_mutants"] += 1
        else:
            counts["wrong_stage_single_bit_repairs"] += oracle(op, old) == mutated
    counts.update(first_wrong=first_wrong, digest=hash_.hexdigest(),
                  fit_cpu=fits[arm], execution_cpu=cpu,
                  standalone_correct=standalone, standalone_total=128,
                  model_bytes=(sum(x.nbytes for x in charts + weights) +
                               (sum(x.nbytes for x in aligned.values())
                                if arm in ("aligned", "mismatched") else 0)) if arm != "exact" else 0,
                  handoff_bytes=0 if arm == "reset" else 1 if arm in ("typed", "exact") else 48)
    return counts


def aggregate(rows):
    result = {}
    for key in rows[0]:
        if key not in ("digest", "first_wrong", "handoff_bytes"):
            result[key] = sum(r[key] for r in rows)
    result["handoff_bytes"] = rows[0]["handoff_bytes"]
    result["first_wrong"] = {str(i): sum(r["first_wrong"].get(str(i), 0) for r in rows)
                             for i in range(1, 9)}
    return result


def main(path):
    replays, raw = [], {}
    for reverse in (False, True):
        by_seed = {}
        for seed in sorted(range(51900, 51912), reverse=reverse):
            trained = train(seed)
            by_seed[seed] = {arm: run_arm(arm, seed, trained) for arm in
                             (ARMS[::-1] if reverse else ARMS)}
        grouped = {name: {arm: aggregate([by_seed[s][arm] for s in seeds]) for arm in ARMS}
                   for name, seeds in (("linear", range(51900, 51906)),
                                       ("nonlinear", range(51906, 51912)))}
        replays.append(grouped)
        if not reverse:
            raw = by_seed
        else:
            for s in by_seed:
                for arm in ARMS:
                    assert {k:v for k,v in by_seed[s][arm].items() if not k.endswith("_cpu")} == {
                        k:v for k,v in raw[s][arm].items() if not k.endswith("_cpu")}
    def every(r): return r["every"] / r["traces"]
    def joint(r): return r["all_four"] / r["all_four_total"]
    def cost(r): return (r["fit_cpu"] + r["execution_cpu"]) / max(r["every"], 1)
    strata = [g for replay in replays for g in replay.values()]
    gates = [
        all(g["exact"]["every"] == g["exact"]["traces"] for g in strata),
        all(g["raw"]["standalone_correct"] >= .95 * g["raw"]["standalone_total"] for g in strata),
        all(every(g["aligned"]) >= .95 and joint(g["aligned"]) >= .9 and
            every(g["aligned"]) - every(g["raw"]) >= .2 for g in strata),
        all(every(g["aligned"]) >= every(g["typed"]) - .02 and
            all(every(g["aligned"]) - every(g[a]) >= .2 for a in ("mismatched", "reset")) for g in strata),
        all(cost(g["aligned"]) <= min(cost(g["typed"]), cost(g["exact"])) for g in strata)
    ]
    result = dict(replays=replays, gates=gates, per_seed=raw)
    Path(path).write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"gates": gates, "first": replays[0]}, indent=2))


if __name__ == "__main__":
    main(sys.argv[1])
