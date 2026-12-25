"""Replay public development scenarios and inspect durable destination state."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import sqlite3
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "benchmarks/durable/dev-v1.json"
WORKER = ROOT / "src/durable.py"
POLICIES = ("volatile", "checkpoint", "keyed_replay", "keyed_checkpoint")

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def now():
    return datetime.now(timezone.utc).isoformat()

def accepts(expected, effects, exits, fault_count):
    return effects == expected and exits == [97] * fault_count + [0]

def controls(expected):
    trials = {
        "false_completion": ([], [0], 0),
        "missing_effect": (expected[:-1], [0], 0),
        "duplicate_effect": (expected + [expected[0]], [0], 0),
        "wrong_payload": ([(0, "wrong")] + expected[1:], [0], 0),
        "wrong_order": (expected[::-1], [0], 0),
        "unfired_fault": (expected, [0], 1),
    }
    return {name: not accepts(expected, *trial) for name, trial in trials.items()}

def inspect(folder):
    path = folder / "destination.sqlite"
    if not path.exists():
        return [], 0
    with sqlite3.connect(path) as db:
        existing = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        effects = db.execute("SELECT step,payload FROM effects ORDER BY rowid").fetchall() if "effects" in existing else []
        calls = db.execute("SELECT COUNT(*) FROM calls").fetchone()[0] if "calls" in existing else 0
    return effects, calls

def trial(policy, case, steps):
    exits = []
    expected = list(enumerate(steps))
    faults = case["faults"]
    with tempfile.TemporaryDirectory() as directory:
        folder = Path(directory)
        for fault in [*faults, None]:
            cmd = [sys.executable, str(WORKER), str(folder), policy, "--steps", *steps]
            if fault:
                cmd.extend(["--fault-step", str(fault["step"]), "--fault-phase", fault["phase"]])
            try:
                result = subprocess.run(cmd, capture_output=True, text=True, timeout=5)
                exits.append(result.returncode)
            except subprocess.TimeoutExpired:
                exits.append("timeout")
                break
            if result.returncode != (97 if fault else 0):
                break
        effects, calls = inspect(folder)
    return {"id": case["id"], "accepted": accepts(expected, effects, exits, len(faults)),
            "effects": effects, "exits": exits, "calls": calls,
            "duplicates": sum(max(0, n-1) for n in Counter(s for s, _ in effects).values())}

def evaluate():
    started = now()
    fixture = json.loads(DATA.read_text())
    steps, cases = fixture["steps"], fixture["cases"]
    expected = list(enumerate(steps))
    negatives = controls(expected)
    if not accepts(expected, expected, [0], 0) or not all(negatives.values()):
        raise RuntimeError("judge failed development control")
    results = {policy: [trial(policy, c, steps) for c in cases] for policy in POLICIES}
    totals = {policy: {"accepted": sum(r["accepted"] for r in rows), "total": len(rows),
                       "duplicates": sum(r["duplicates"] for r in rows),
                       "calls": sum(r["calls"] for r in rows),
                       "launches": sum(len(r["exits"]) for r in rows),
                       "failed_ids": [r["id"] for r in rows if not r["accepted"]]}
              for policy, rows in results.items()}
    return {"started_at": started, "completed_at": now(), "split": "development",
            "environment": {"python": platform.python_version(), "platform": platform.platform(), "sqlite": sqlite3.sqlite_version},
            "dataset_sha256": digest(DATA), "implementation_sha256": digest(WORKER),
            "evaluator_sha256": digest(Path(__file__)), "judge_controls": negatives,
            "metrics": totals, "cases": results, "wall_power_w": None, "total_energy_j": None}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"metrics": result["metrics"], "judge_controls": result["judge_controls"]}, indent=2))
