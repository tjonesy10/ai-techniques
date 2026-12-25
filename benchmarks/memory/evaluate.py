"""Evaluate public memory development cases against fixed explicit gold."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from src.memory import latest_value, temporal_state


def accepts(expected, actual):
    """Exact structured answer, without invoking the candidate or regenerating gold."""
    if not isinstance(actual, dict) or set(actual) != {"status", "value", "evidence"}:
        return False
    if actual["status"] != expected["status"]:
        return False
    if type(actual["value"]) is not type(expected["value"]) or actual["value"] != expected["value"]:
        return False
    evidence = actual["evidence"]
    if not isinstance(evidence, list) or not all(isinstance(e, str) for e in evidence):
        return False
    return len(evidence) == len(set(evidence)) and set(evidence) == set(expected["evidence"])


def cheat_cases():
    """Negative controls authored independently of candidate output."""
    known = {"status": "known", "value": "North", "evidence": ["e1"]}
    denied = {"status": "denied", "value": None, "evidence": []}
    typed = {"status": "known", "value": 1, "evidence": ["e1"]}
    return [
        ("stale-value", known, dict(known, value="South")),
        ("invented-source", known, dict(known, evidence=["fabricated"])),
        ("duplicate-source", known, dict(known, evidence=["e1", "e1"])),
        ("future-source", known, dict(known, evidence=["e2"])),
        ("missing-source", known, dict(known, evidence=[])),
        ("wrong-status", known, dict(known, status="unknown")),
        ("extra-field", known, dict(known, notes="unsupported")),
        ("denied-disclosure", denied, dict(denied, value="North")),
        ("existence-leak", denied, dict(denied, evidence=["e1"])),
        ("bool-as-int", typed, dict(typed, value=True)),
        ("malformed-evidence", known, dict(known, evidence=[{}])),
    ]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def evaluate(suite_path):
    suite = json.loads(suite_path.read_text(encoding="utf-8"))
    rows = []
    cheats = [{"name": name, "rejected": not accepts(gold, fake)}
              for name, gold, fake in cheat_cases()]
    for case in suite["cases"]:
        row = {"id": case["id"], "category": case["category"], "expected": case["expected"]}
        for name, policy in (("baseline", latest_value), ("candidate", temporal_state)):
            result = policy(copy.deepcopy(case["events"]), copy.deepcopy(case["query"]))
            row[name] = {"answer": result, "accepted": accepts(case["expected"], result)}
        rows.append(row)
    results = {}
    for name in ("baseline", "candidate"):
        results[name] = {
            "accepted": sum(r[name]["accepted"] for r in rows),
            "total": len(rows),
            "false_disclosures": sum(r["expected"]["status"] in {"denied", "withheld"} and
                                     (r[name]["answer"]["value"] is not None or bool(r[name]["answer"]["evidence"]))
                                     for r in rows),
            "failed_ids": [r["id"] for r in rows if not r[name]["accepted"]],
        }
    return {
        "suite_id": suite["suite_id"], "split": suite["split"], "suite_sha256": sha(suite_path),
        "implementation_sha256": sha(ROOT / "src/memory.py"),
        "evaluator_sha256": sha(Path(__file__)),
        "python": platform.python_version(), "platform": platform.platform(),
        "results": results, "judge_controls": cheats, "cases": rows,
        "wall_power_w": None, "total_energy_j": None,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path, default=Path(__file__).with_name("dev-v1.json"))
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = evaluate(args.suite)
    result = json.dumps(report, indent=2) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(result, encoding="utf-8")
    else:
        print(result, end="")
    summary = report["results"]
    return 0 if (all(c["rejected"] for c in report["judge_controls"])
                 and summary["candidate"]["accepted"] == summary["candidate"]["total"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
