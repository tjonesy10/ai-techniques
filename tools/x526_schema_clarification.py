"""Retrospective candidate-identification study, not source-to-program inference."""
import datetime
import json
from collections import Counter
from pathlib import Path
from importlib.metadata import version
import sys
import time

from tools.x525_schema_witnesses import accepts, canonical, digest, domain, groups, proposals

POLICIES = ("passive", "first_split", "balanced")
SEEDS = ("none", "first_positive", "all_official")
BUDGET = 4


def choose(pool, unused, policy):
    if policy == "passive":
        return next(iter(unused), None)
    best = None
    best_score = 0
    for i in unused:
        yes = sum(row[i] for row in pool)
        score = min(yes, len(pool) - yes)
        if score > best_score:
            if policy == "first_split":
                return i
            best, best_score = i, score
    return best


def identify(pool, labels, n, policy, oracle):
    """Selection sees only candidate predictions; oracle accessed after selection."""
    known = dict(labels)
    survivors = [row for row in pool if all(row[i] == y for i, y in known.items())]
    snapshots = [tuple(survivors)]
    asked = []
    for _ in range(BUDGET):
        if len(survivors) > 1:
            i = choose(survivors, (i for i in range(n) if i not in known), policy)
            if i is None:
                raise AssertionError("distinct signatures must disagree")
            y = oracle(i)
            asked.append((i, y))
            known[i] = y
            survivors = [row for row in survivors if row[i] == y]
        snapshots.append(tuple(survivors))
    return snapshots, asked


def outcome(pool, gold):
    if not pool:
        return "empty"
    if len(pool) > 1:
        return "multiple"
    return "correct" if pool[0] == gold else "wrong"


def run(source, reverse=False):
    from jsonschema import Draft202012Validator
    if version("jsonschema") != "4.26.0":
        raise ValueError("reference version mismatch")
    start = time.perf_counter()
    stats = {}
    audit_counts = Counter()
    timings = Counter()
    receipts = []
    gs = list(groups(source))
    for name, sha, index, group in reversed(gs) if reverse else gs:
        t = time.process_time()
        schema, tests = group["schema"], group["tests"]
        vals = domain(schema, tests)
        ix = {canonical(x): i for i, x in enumerate(vals)}
        ref = Draft202012Validator(schema)
        gold = tuple(ref.is_valid(x) for x in vals)
        audit_counts["groups"] += 1
        official = [(ix[canonical(row["data"])], row["valid"]) for row in tests]
        for i, y in official:
            audit_counts["labels"] += 1
            audit_counts["label_matches"] += gold[i] == y == accepts(schema, vals[i])
        candidate_map = {}
        ps = list(proposals(schema))
        for _, p in reversed(ps) if reverse else ps:
            sig = tuple(accepts(p, x) for x in vals)
            independent = tuple(Draft202012Validator(p).is_valid(x) for x in vals)
            audit_counts["verdicts"] += len(vals)
            audit_counts["verdict_matches"] += sum(a == b for a, b in zip(sig, independent))
            # Stable representative even when equivalent formulas differ.
            if sig not in candidate_map or canonical(p) < canonical(candidate_map[sig]):
                candidate_map[sig] = p
        timings["prep"] += time.process_time() - t
        seed_map = {"none": [], "first_positive": [row for row in official if row[1]][:1], "all_official": official}
        for family in ("complete", "omitted"):
            pool = sorted(sig for sig in candidate_map if family == "complete" or sig != gold)
            for seed in SEEDS:
                for policy in reversed(POLICIES) if reverse else POLICIES:
                    k = f"{family}/{seed}/{policy}"
                    bucket = stats.setdefault(k, {"trajectory": [Counter() for _ in range(BUDGET+1)], "questions": 0})
                    t = time.process_time()
                    snapshots, asked = identify(pool, seed_map[seed], len(vals), policy, lambda i: ref.is_valid(vals[i]))
                    timings[policy] += time.process_time() - t
                    audit_counts["questions"] += len(asked)
                    audit_counts["verified_questions"] += sum(y == ref.is_valid(vals[i]) == accepts(schema, vals[i]) for i,y in asked)
                    for step, survivors in enumerate(snapshots):
                        known = dict(seed_map[seed]+asked[:step])
                        expected = tuple(sig for sig in pool if all(sig[i] == y for i,y in known.items()))
                        audit_counts["snapshot_checks"] += 1
                        audit_counts["exact_snapshots"] += expected == survivors
                        audit_counts["survivor_checks"] += len(survivors)
                        audit_counts["consistent_survivors"] += sum(all(sig[i] == y for i,y in known.items()) for sig in survivors)
                    outcomes = [outcome(s, gold) for s in snapshots]
                    for step, result in enumerate(outcomes):
                        bucket["trajectory"][step][result] += 1
                    bucket["questions"] += len(asked)
                    witness = None
                    if len(snapshots[-1]) == 1:
                        sig = snapshots[-1][0]
                        other = Draft202012Validator(candidate_map[sig])
                        # Independent full-domain comparison, separate from selection.
                        mismatch = next((i for i,x in enumerate(vals) if ref.is_valid(x) != other.is_valid(x)), None)
                        audit_counts["terminal_unique"] += 1
                        audit_counts["diagnostic_accept"] += mismatch is None
                        audit_counts["diagnostic_wrong_accept"] += mismatch is None and sig != gold
                        if sig != gold:
                            audit_counts["wrong_unique"] += 1
                            if mismatch is not None:
                                witness = (mismatch, ref.is_valid(vals[mismatch]), other.is_valid(vals[mismatch]))
                                audit_counts["verified_wrong_witness"] += witness[1] != witness[2]
                    receipts.append([name,sha,index,k,outcomes,asked,witness])
    complete = [v for k,v in stats.items() if k.startswith("complete/")]
    balanced = stats["complete/none/balanced"]["trajectory"][-1]["correct"]
    gates = [
        audit_counts["groups"] == 24 and audit_counts["labels"] == audit_counts["label_matches"] and audit_counts["verdicts"] == audit_counts["verdict_matches"],
        audit_counts["questions"] == audit_counts["verified_questions"] and audit_counts["survivor_checks"] == audit_counts["consistent_survivors"] and audit_counts["snapshot_checks"] == audit_counts["exact_snapshots"],
        all(not r["wrong"] and not r["empty"] for v in complete for r in v["trajectory"]),
        all(balanced >= stats["complete/none/"+p]["trajectory"][-1]["correct"] for p in ("first_split", "passive")),
        audit_counts["wrong_unique"] == audit_counts["verified_wrong_witness"] and audit_counts["diagnostic_wrong_accept"] == 0,
    ]
    return dict(stats=stats,audit=dict(audit_counts),gates=gates,digest=digest(sorted(receipts)),cpu=dict(timings),wall=time.perf_counter()-start)


if __name__ == "__main__":
    start = datetime.datetime.now(datetime.timezone.utc).isoformat()
    a,b = [run(Path(sys.argv[1]), rev) for rev in (False,True)]
    result = dict(started_at=start, completed_at=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                  replays=[a,b],gates=[x and y for x,y in zip(a["gates"],b["gates"])]+[a["digest"]==b["digest"] and a["stats"]==b["stats"] and a["audit"]==b["audit"]])
    Path(sys.argv[2]).write_text(json.dumps(result,indent=2)+"\n")
    print("gates",result["gates"],"audit",a["audit"],"cpu",a["cpu"])
    for k,v in a["stats"].items():
        print(k,v["trajectory"][-1],v["questions"])
