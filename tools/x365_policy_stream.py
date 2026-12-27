"""Bounded feedback-only policy learning on pinned third-party listing-derived traces."""
from __future__ import annotations

import argparse
import hashlib
import json
import random
import time
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

LABELS = tuple(sorted(("remote_global", "remote_restricted", "hybrid", "onsite", "hold")))
ARMS = ("global", "exact_cumulative", "exact_latest", "scoped_revision")
PHASES = ("v1", "v2", "v3")
AUTHORS = ("control", "notes", "rulebook", "rulebook_rescope")
MANIFEST = Path(__file__).resolve().parents[1] / "runs/X365-heldout-001/source-manifest.json"


def read_jsonl(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def counts(rows):
    n = len(rows)
    stats = {"n": n, "first_ok": sum(r["first_ok"] for r in rows),
             "solved": sum(r["ok"] for r in rows), "attempts": sum(r["attempts"] for r in rows)}
    for phase in PHASES:
        subset = [r for r in rows if r["phase"] == phase]
        stats[f"first_ok_{phase}"] = sum(r["first_ok"] for r in subset)
        stats[f"n_{phase}"] = len(subset)
    hybrid = [r for r in rows if r["mode"] == "hybrid" and r["phase"] != "v1" and not r["nodom"]]
    nodom = [r for r in rows if r["nodom"] and r["phase"] == "v3"]
    before = [r for r in rows if r["nodom"] and r["phase"] != "v3"]
    stats.update(stale_hybrid=sum(r["first"] == "onsite" for r in hybrid), n_hybrid_after=len(hybrid),
                 stale_hold=sum(r["first"] == "hold" for r in nodom), n_nodom_v3=len(nodom),
                 hold_learned_v1=sum(r["first"] == "hold" for r in before), n_nodom_before=len(before))
    return stats


def load_source(source):
    manifest = json.loads(MANIFEST.read_text())
    for name, info in manifest["files"].items():
        raw = (source / name).read_bytes()
        assert len(raw) == info["bytes"]
        assert hashlib.sha256(raw).hexdigest() == info["sha256"]
        assert hashlib.sha1(f"blob {len(raw)}\0".encode() + raw).hexdigest() == info["git_blob_sha1"]
    records = read_jsonl(source / "records.jsonl")
    logs = read_jsonl(source / "task_log.jsonl")
    summaries = read_jsonl(source / "run_summary.jsonl")
    assert (len(records), len(logs), len(summaries)) == (200, 2400, 12)
    by_id = {r["id"]: r for r in records}
    assert len(by_id) == len(records)
    grouped = defaultdict(list)
    for row in logs:
        grouped[(row["arm"], row["seed"])].append(row)
    expected = {(arm, seed) for arm in AUTHORS for seed in (1, 2, 3)}
    assert set(grouped) == expected
    summarymap = {(s["arm"], s["seed"]): s for s in summaries}
    assert set(summarymap) == expected
    identity = {}
    authored = defaultdict(list)
    for key, group in sorted(grouped.items()):
        group.sort(key=lambda r: r["task"])
        assert [r["task"] for r in group] == list(range(1, 201))
        assert len({row["id"] for row in group}) == 200 and {row["id"] for row in group} == set(by_id)
        for i, row in enumerate(group, 1):
            record = by_id[row["id"]]
            assert row["id"] == record["id"] and row["mode"] == record["work_mode"]
            assert row["nodom"] == (not bool(record["domain"]))
            assert row["want"] in LABELS and row["first_ok"] == (row["first"] == row["want"])
            assert 1 <= row["attempts"] <= 3 and (not row["first_ok"] or (row["attempts"] == 1 and row["ok"]))
            feat = (str(record["work_mode"]), bool(record["domain"]), bool(record["hiring_countries"]))
            # Public source policy is used only as an integrity check, never in the learner.
            phase = "v1" if i < 71 else "v2" if i < 141 else "v3"
            assert row["phase"] == phase
            true = ("hold" if not feat[1] and phase != "v3" else
                    ("remote_restricted" if feat[2] else "remote_global") if feat[0] == "remote" else
                    "hybrid" if feat[0] == "hybrid" and phase != "v1" else "onsite")
            assert row["want"] == true
            item = (i, feat, true, phase)
            if i in identity:
                assert identity[i] == item
            identity[i] = item
        derived = counts(group)
        assert all(summarymap[key][k] == v for k, v in derived.items()), key
        authored[key[0]].append({"seed": key[1], **derived,
                                  "reported_cost_vs_control": summarymap[key]["cost_vs_control"]})
    return [identity[i] for i in range(1, 201)], dict(authored)


def orders(tasks):
    yield "source", tasks
    for seed in (71, 141):
        rng = random.Random(seed)
        stream = []
        for phase in PHASES:
            subset = [x for x in tasks if x[3] == phase]
            rng.shuffle(subset)
            stream.extend(subset)
        yield f"within_phase_{seed}", stream


def scope(x, mask):
    return tuple(x[i] for i in range(3) if mask & (1 << i))


def prob(counts_):
    p, n = counts_
    return Fraction(p+1, p+n+2)


class Learner:
    """No phase/index/ground truth in this interface."""
    def __init__(self, arm):
        self.arm = arm
        self.table = {}
        self.resets = 0

    def masks(self):
        return (0,) if self.arm == "global" else tuple(range(8)) if self.arm == "scoped_revision" else (0, 7)

    def get(self, x, mask, label):
        return self.table.get((mask, scope(x, mask), label), (0, 0))

    def rank(self, features, unavailable):
        def score(label):
            g = prob(self.get(features, 0, label))
            if self.arm == "global":
                return (g,)
            if self.arm != "scoped_revision":
                e = self.get(features, 7, label)
                return (prob(e) if sum(e) else g, g)
            eligible = [(m.bit_count(), sum(self.get(features, m, label)), m)
                        for m in self.masks() if sum(self.get(features, m, label))]
            chosen = max(eligible)[2] if eligible else 0
            return (prob(self.get(features, chosen, label)),)
        return max((a for a in LABELS if a not in unavailable), key=score)

    def update(self, x, label, yes):
        for m in self.masks():
            k = (m, scope(x, m), label)
            p, n = self.table.get(k, (0, 0))
            if m and self.arm == "exact_latest":
                p, n = 0, 0
            if m and self.arm == "scoped_revision" and ((yes and n and not p) or (not yes and p and not n)):
                p, n = 0, 0
                self.resets += 1
            self.table[k] = (p+int(yes), n+int(not yes))


def run(arm, stream):
    learner = Learner(arm)
    receipts = []
    t = time.process_time()
    for ordinal, features, true, phase in stream:
        rejected = set()
        acts = []
        for _ in range(3):
            a = learner.rank(features, rejected)
            ok = a == true
            acts.append([a, ok])
            learner.update(features, a, ok)
            if ok:
                break
            rejected.add(a)
        receipts.append({"source_ordinal": ordinal, "features": features, "truth": true,
                         "phase": phase, "acts": acts})
    return receipts, {"cpu_s": time.process_time()-t, "counters": len(learner.table),
                      "resets": learner.resets, "archived_feedback": sum(len(r["acts"]) for r in receipts)}


def own_stats(rows):
    rows2 = [{"first_ok": x["acts"][0][1], "ok": x["acts"][-1][1], "attempts": len(x["acts"]),
              "phase": x["phase"], "mode": x["features"][0], "nodom": not x["features"][1],
              "first": x["acts"][0][0]} for x in rows]
    result = counts(rows2)
    result["failed_attempts"] = sum(len(x["acts"])-int(x["acts"][-1][1]) for x in rows)
    for name, predicate, start in (("hybrid", lambda r: r["features"][0] == "hybrid" and r["features"][1], "v2"),
                                     ("hold", lambda r: not r["features"][1], "v3")):
        seen = False
        affected = 0
        recovery = None
        for i, row in enumerate(rows):
            if row["phase"] == start:
                if not seen:
                    begin = i
                seen = True
            if seen and predicate(row):
                affected += 1
                if row["acts"][0][1]:
                    recovery = {"tasks_since_boundary": i-begin+1, "affected_cases": affected}
                    break
        result[f"recovery_{name}"] = recovery
    return result


def independent_rank(arm, features, rejected, history):
    # Deliberately reconstruct each scoped label from individual past outcomes
    # rather than sharing the learner counter state or selection routine.
    masks = [0] if arm == "global" else list(range(8)) if arm == "scoped_revision" else [0, 7]
    def stats(mask, label):
        pos = neg = 0
        for f, attempted, accepted in history:
            if attempted != label or any(mask & (1 << i) and f[i] != features[i] for i in range(3)):
                continue
            if mask != 0:
                if arm == "exact_latest":
                    pos = neg = 0
                elif arm == "scoped_revision":
                    if (accepted and pos == 0 and neg > 0) or (not accepted and neg == 0 and pos > 0):
                        pos = neg = 0
            if accepted:
                pos += 1
            else:
                neg += 1
        return pos, neg
    def smoothed(pn):
        return Fraction(pn[0]+1, sum(pn)+2)
    ranking = []
    for a in LABELS:
        if a in rejected:
            continue
        v = {m: stats(m, a) for m in masks}
        if arm == "global":
            score = (smoothed(v[0]),)
        elif arm == "scoped_revision":
            candidates = sorted((m for m in masks if sum(v[m])),
                                key=lambda m: (len([i for i in range(3) if m & 1 << i]), sum(v[m]), m))
            score = (smoothed(v[candidates[-1] if candidates else 0]),)
        else:
            glob = smoothed(v[0])
            score = (smoothed(v[7]) if sum(v[7]) else glob, glob)
        ranking.append((a, score))
    ranking.sort(key=lambda pair: pair[1], reverse=True)
    return ranking[0][0]


def audit(tasks, authored, out):
    raw = json.loads((out/"rows.json").read_text())
    report = json.loads((out/"report.json").read_text())
    assert report["author_recomputed"] == authored
    assert set(raw) == {"source", "within_phase_71", "within_phase_141"}
    total = decisions = 0
    for name, stream in orders(tasks):
        assert set(raw[name]) == set(ARMS)
        for arm in ARMS:
            history = []
            rows = raw[name][arm]
            assert len(rows) == len(stream)
            for row, (ordinal, feat, truth, phase) in zip(rows, stream):
                assert (row["source_ordinal"], tuple(row["features"]), row["truth"], row["phase"]) == (ordinal, feat, truth, phase)
                assert 1 <= len(row["acts"]) <= 3
                seen = set()
                for i, (a, accepted) in enumerate(row["acts"]):
                    assert a not in seen and a in LABELS and type(accepted) == bool
                    assert independent_rank(arm, feat, seen, history) == a
                    assert accepted == (a == truth)
                    assert not accepted or i == len(row["acts"])-1
                    history.append((feat, a, accepted))
                    seen.add(a)
                    decisions += 1
                assert row["acts"][-1][1] or len(row["acts"]) == 3
                total += 1
            score = own_stats(rows)
            assert all(report["runs"][name][arm][k] == v for k, v in score.items())
    result = {"source_join_rows": 2400, "source_summaries": 12, "learner_tasks": total,
              "independently_replayed_attempts": decisions}
    (out/"audit.json").write_text(json.dumps(result, indent=2)+"\n")
    print(json.dumps(result))


def score(tasks, authored, out):
    rows = {}
    runs = {}
    for name, stream in orders(tasks):
        rows[name] = {}
        runs[name] = {}
        for arm in ARMS:
            rec, resources = run(arm, stream)
            rows[name][arm] = rec
            runs[name][arm] = {**own_stats(rec), **resources}
    r = runs["source"]
    s, c, l = (r[a] for a in ("scoped_revision", "exact_cumulative", "exact_latest"))
    author_control = sum(a["first_ok"] for a in authored["control"])/3
    gates = {"first_try": s["first_ok"] >= c["first_ok"], "accepted": s["solved"] >= c["solved"],
             "attempts": s["attempts"] <= c["attempts"],
             "stale": s["stale_hybrid"]+s["stale_hold"] <= l["stale_hybrid"]+l["stale_hold"],
             "descriptive_author_control": s["first_ok"] >= author_control}
    report = {"runs": runs, "author_recomputed": authored, "gates": gates,
              "source_join_rows": 2400, "source_summaries": 12}
    out.mkdir(parents=True, exist_ok=True)
    (out/"rows.json").write_text(json.dumps(rows, indent=2, sort_keys=True)+"\n")
    (out/"report.json").write_text(json.dumps(report, indent=2, sort_keys=True)+"\n")
    print(json.dumps({"runs": runs, "gates": gates}))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--audit", action="store_true")
    a = parser.parse_args()
    tasks, authored = load_source(a.source)
    if a.audit:
        audit(tasks, authored, a.output)
    else:
        score(tasks, authored, a.output)


if __name__ == "__main__":
    main()
