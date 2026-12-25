"""Write retrospective preregistrations for historical experiments and contemporaneous rows for new work."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.lab_io import load_jsonl, write_jsonl
from tools.validate_prereg import payload_hash

def git_commit_time(commit: str | None) -> str | None:
    if not commit:
        return None
    try:
        out = subprocess.check_output(
            ["git", "show", "-s", "--format=%cI", commit],
            cwd=ROOT,
            text=True,
        ).strip()
    except subprocess.CalledProcessError:
        return None
    if out.endswith("+00:00"):
        return out.replace("+00:00", "Z")
    return out


def protocol_for(experiment: dict, run: dict | None) -> str:
    if run and isinstance(run.get("protocol"), str) and (ROOT / run["protocol"]).exists():
        return run["protocol"]
    guess = f"docs/{experiment['id'].lower()}-proving-ground.md"
    return guess if (ROOT / guess).exists() else "docs/experiment-protocol.md"


def retrospective_row(experiment: dict, run: dict | None) -> dict:
    registered = None
    if run:
        registered = git_commit_time(run.get("registered_protocol_commit")) or run.get("started_at")
    registered = registered or "2026-12-25T00:00:00Z"
    split = (run or {}).get("split") or experiment.get("status") or "unspecified"
    row = {
        "id": f"PRE-{experiment['id']}",
        "experiment_id": experiment["id"],
        "registered_at": registered,
        "registration_kind": "retrospective",
        "hypothesis": experiment.get("hypothesis") or "",
        "primary_metric": experiment.get("metrics") or "",
        "baseline": experiment.get("baseline") or "",
        "heldout_split": split,
        "success_threshold": experiment.get("acceptance") or "",
        "analysis_plan": experiment.get("design") or "",
        "protocol_path": protocol_for(experiment, run),
    }
    row["frozen_hash"] = payload_hash(row)
    return row


def contemporaneous_row(spec: dict) -> dict:
    row = dict(spec)
    row["registration_kind"] = "contemporaneous"
    row["frozen_hash"] = payload_hash(row)
    return row


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--contemporaneous", type=Path, help="JSON file with new contemporaneous prereg rows")
    args = parser.parse_args()
    experiments = load_jsonl(ROOT / "data" / "experiments.jsonl")
    runs = {row["id"]: row for row in load_jsonl(ROOT / "data" / "runs.jsonl")}
    existing = []
    path = ROOT / "data" / "preregistrations.jsonl"
    if path.exists():
        existing = load_jsonl(path)
    by_exp = {row["experiment_id"]: row for row in existing}

    latest_run = {}
    for experiment in experiments:
        chosen = None
        for run_id in experiment.get("run_ids") or []:
            chosen = runs.get(run_id) or chosen
        latest_run[experiment["id"]] = chosen

    rows = []
    for experiment in experiments:
        number = int(experiment["id"][1:]) if experiment["id"][1:].isdigit() else 0
        if experiment["id"] in by_exp and by_exp[experiment["id"]].get("registration_kind") == "contemporaneous":
            rows.append(by_exp[experiment["id"]])
            continue
        if number >= 83 or experiment["id"] in {"X78", "X79"}:
            if experiment["id"] in by_exp:
                rows.append(by_exp[experiment["id"]])
            continue
        rows.append(retrospective_row(experiment, latest_run.get(experiment["id"])))

    if args.contemporaneous:
        extra = json.loads(args.contemporaneous.read_text(encoding="utf-8"))
        now_ids = {row["experiment_id"] for row in extra}
        rows = [row for row in rows if row["experiment_id"] not in now_ids]
        for spec in extra:
            rows.append(contemporaneous_row(spec))

    rows.sort(key=lambda row: int(row["experiment_id"][1:]) if row["experiment_id"][1:].isdigit() else 0)
    write_jsonl(path, rows)
    print(f"WROTE: {path.relative_to(ROOT)} ({len(rows)} rows)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
