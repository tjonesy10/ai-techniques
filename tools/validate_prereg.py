"""Validate preregistrations against experiments and runs. Stdlib only."""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.lab_io import load_jsonl

REQUIRED = (
    "id",
    "experiment_id",
    "registered_at",
    "registration_kind",
    "hypothesis",
    "primary_metric",
    "baseline",
    "heldout_split",
    "success_threshold",
    "analysis_plan",
    "protocol_path",
    "frozen_hash",
)
KINDS = frozenset({"contemporaneous", "retrospective"})
NEW_EXPERIMENT_MIN = 83


def parse_time(value: str) -> datetime:
    text = value.replace("Z", "+00:00")
    return datetime.fromisoformat(text)


def canonical_payload(row: dict) -> dict:
    return {key: row[key] for key in REQUIRED if key != "frozen_hash"}


def payload_hash(row: dict) -> str:
    blob = json.dumps(canonical_payload(row), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()


def experiment_number(identifier: str) -> int | None:
    if identifier.startswith("X") and identifier[1:].isdigit():
        return int(identifier[1:])
    return None


def verified_transition_freeze(root: Path, row: dict, runs: list[dict]) -> bool:
    """Only X88 predates the new ledger on its independent development branch.

    Retain the original git freeze as evidence without backdating its ledger row.
    Every later experiment must have a contemporaneous structured registration.
    """
    if row.get("experiment_id") != "X88" or row.get("registration_kind") != "retrospective":
        return False
    expected = {
        "protocol_commit": "4f62d3e162a620415aef36bafd32f5fcfa9af28b",
        "freeze_commit": "8037ce63f5fe3ae444fd0c205e870e2ee875faa3",
        "results_commit": "d6bb054fff9d253e96fa349ece4fc430139b649e",
        "registered_at": "2026-12-25T18:30:37Z",
        "freeze_commit_time": "2026-12-25T18:31:07Z",
        "results_commit_time": "2026-12-25T18:32:44Z",
        "protocol_path": "docs/reward-shaping-proving-ground.md",
        "protocol_sha256": "0b84007d9e163bdf72319761bbf7c7841205e61bf9ebd7851d8e945908ea8187",
        "frozen_hash": "c10ce0e5c13972e7d8167d23f9b98c83e1f216c9737448c7b23b60e6336452d5",
    }
    if any(row.get(key) != value for key, value in expected.items()):
        return False
    try:
        if parse_time(row["ledger_recorded_at"]) < parse_time(row["results_commit_time"]):
            return False
        if hashlib.sha256((root / row["protocol_path"]).read_bytes()).hexdigest() != row["protocol_sha256"]:
            return False
    except (KeyError, ValueError, OSError):
        return False
    linked = [r for r in runs if r.get("experiment_id") == "X88"]
    if len(linked) != 1:
        return False
    run = linked[0]
    return (
        run.get("registered_protocol_commit") == row["protocol_commit"]
        and run.get("frozen_implementation_commit") == row["freeze_commit"]
        and run.get("preregistration_id") == row["id"]
        and run.get("measurement_time_bounds", {}).get("not_before") == row["freeze_commit_time"]
        and run.get("measurement_time_bounds", {}).get("not_after") == row["results_commit_time"]
    )


def validate(root: Path) -> list[str]:
    errors = []
    experiments = {row["id"]: row for row in load_jsonl(root / "data" / "experiments.jsonl")}
    runs = load_jsonl(root / "data" / "runs.jsonl")
    prereg_path = root / "data" / "preregistrations.jsonl"
    if not prereg_path.exists():
        return ["data/preregistrations.jsonl: missing"]
    preregs = load_jsonl(prereg_path)
    by_experiment = {}
    seen = set()
    for index, row in enumerate(preregs, 1):
        loc = f"data/preregistrations.jsonl:{index}"
        missing = [key for key in REQUIRED if key not in row]
        if missing:
            errors.append(f"{loc}: missing {', '.join(missing)}")
            continue
        if row["id"] in seen:
            errors.append(f"{loc}: duplicate id {row['id']}")
        seen.add(row["id"])
        if row["registration_kind"] not in KINDS:
            errors.append(f"{loc}: registration_kind must be contemporaneous or retrospective")
        if row["experiment_id"] not in experiments:
            errors.append(f"{loc}: unknown experiment {row['experiment_id']}")
        if row["experiment_id"] in by_experiment:
            errors.append(f"{loc}: duplicate preregistration for {row['experiment_id']}")
        by_experiment[row["experiment_id"]] = row
        expected = payload_hash(row)
        if row["frozen_hash"] != expected:
            errors.append(f"{loc}: frozen_hash mismatch")
        protocol = root / row["protocol_path"]
        if not protocol.exists():
            errors.append(f"{loc}: missing protocol {row['protocol_path']}")
        try:
            parse_time(row["registered_at"])
        except ValueError:
            errors.append(f"{loc}: registered_at is not an ISO timestamp")

    for experiment_id, experiment in experiments.items():
        number = experiment_number(experiment_id)
        prereg = by_experiment.get(experiment_id)
        if number is not None and number >= NEW_EXPERIMENT_MIN and experiment.get("status") != "planned":
            if prereg is None:
                errors.append(f"{experiment_id}: completed experiment after X81 needs a preregistration")
            elif prereg.get("registration_kind") != "contemporaneous" and not verified_transition_freeze(root, prereg, runs):
                errors.append(f"{experiment_id}: new experiments need a contemporaneous preregistration")
        if experiment_id in {"X78", "X79"} and experiment.get("status") != "planned" and prereg is None:
            errors.append(f"{experiment_id}: efficiency experiment needs a preregistration")

    runs_by_experiment = {}
    for run in runs:
        runs_by_experiment.setdefault(run.get("experiment_id"), []).append(run)

    for experiment_id, prereg in by_experiment.items():
        if prereg.get("registration_kind") != "contemporaneous":
            continue
        try:
            registered = parse_time(prereg["registered_at"])
        except (KeyError, ValueError):
            continue
        for run in runs_by_experiment.get(experiment_id, []):
            started = run.get("started_at")
            if not started:
                continue
            try:
                started_at = parse_time(started)
            except ValueError:
                errors.append(f"{run.get('id')}: started_at is not an ISO timestamp")
                continue
            if started_at < registered:
                errors.append(
                    f"{run.get('id')}: results predate preregistration {prereg['id']} "
                    f"({started} < {prereg['registered_at']})"
                )
            recorded = run.get("preregistration_id")
            if recorded and recorded != prereg["id"]:
                errors.append(f"{run.get('id')}: preregistration_id does not match {prereg['id']}")
            threshold = run.get("success_threshold")
            if threshold is not None and threshold != prereg.get("success_threshold"):
                deviations = str(run.get("deviations") or "")
                if "threshold" not in deviations.lower():
                    errors.append(
                        f"{run.get('id')}: success threshold changed after preregistration without a recorded deviation"
                    )
    return errors


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    root = args.root.resolve()
    sys.path.insert(0, str(root))
    errors = validate(root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"INVALID: {len(errors)} preregistration problem(s)", file=sys.stderr)
        return 1
    print("VALID: preregistrations match experiments and runs")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
