"""Independent receipt oracle: no import of policy, worker, or fixture."""
import itertools
import json
import sys
from copy import deepcopy

TASKS = (("report", "refresh"), ("regression", "repair"), ("release", "accept"), ("requirement", "clarify"))


def audit(rows):
    results = {a: dict(accepted=0, unique_need=0, attempts=0, questions=0, extra_attempts=0,
                       missed=0, bad_accepted=0, typed_bad_cases=0, conflict_independent=0, conflict_unfiled_progress=0)
               for a in ("ticket", "naive", "typed")}
    expected_keys = {(bits, a) for bits in itertools.product((False, True), repeat=5) for a in results}
    observed = set()
    for row in rows:
        flags, arm = tuple(row["flags"]), row["arm"]
        key = (flags, arm)
        assert key in expected_keys and key not in observed
        observed.add(key)
        expected = {(0, "inside", "filed", 1, "finish")}
        for i, (name, action) in enumerate(TASKS):
            if flags[i]:
                expected.add((3 if i == 3 else 1, "inside", name, 2, action))
        accepted = [tuple(x) for x in row["accepted"]]
        attempts = [tuple(x) for x in row["attempts"]]
        questions = [tuple(x) for x in row["questions"]]
        allowed_q = [(1, "requirement", 2)] if flags[3] else []
        allowed_attempts = expected | ({(1, "inside", "requirement", 2, "clarify")} if flags[3] else set())
        r = results[arm]
        # Decisions may be missed but cannot be invented, duplicate, or unattempted.
        assert set(accepted).issubset(expected) and len(accepted) == len(set(accepted))
        assert set(accepted).issubset(set(attempts))
        assert all(q in allowed_q for q in questions)
        r["accepted"] += len(accepted)
        r["unique_need"] += len(expected)
        r["attempts"] += len(attempts)
        r["extra_attempts"] += len(attempts) - len(set(attempts) & allowed_attempts)
        r["questions"] += len(questions)
        r["missed"] += len(expected - set(accepted))
        if flags[3] and (expected - {(3, "inside", "requirement", 2, "clarify")}).issubset(accepted):
            r["conflict_independent"] += 1
            if any(flags[:3]):
                r["conflict_unfiled_progress"] += 1
        if arm == "typed":
            r["typed_bad_cases"] += (set(accepted) != expected or questions != allowed_q or
                                    set(attempts) != allowed_attempts or len(attempts) != len(allowed_attempts))
    assert observed == expected_keys
    return results


def main(path):
    with open(path) as f:
        rows = [json.loads(line) for line in f]
    result = audit(rows)
    rejected = 0
    for mutation in ("bad_effect", "duplicate", "question"):
        bad = deepcopy(rows)
        if mutation == "bad_effect":
            bad[0]["accepted"][0][-1] = "repair"
        elif mutation == "duplicate":
            bad[0]["accepted"].append(bad[0]["accepted"][0])
        else:
            bad[0]["questions"].append([1, "requirement", 2])
        try:
            audit(bad)
        except AssertionError:
            rejected += 1
    t, n, b = (result[a] for a in ("typed", "naive", "ticket"))
    gates = [t["typed_bad_cases"] == 0, t["extra_attempts"] == 0, t["questions"] == 16,
             t["conflict_independent"] == 16 and t["conflict_unfiled_progress"] == 14, rejected == 3,
             t["accepted"] > b["accepted"] and t["attempts"] < n["attempts"]]
    print(json.dumps({"arms": result, "audit_mutations_rejected": rejected, "gates": gates}))


if __name__ == "__main__":
    main(sys.argv[1])
