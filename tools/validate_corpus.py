"""Validate the on-disk research ledger, without dependencies or network access."""
from __future__ import annotations

import argparse
import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

# Required keys are the stable minimum contract, not a closed schema.
REQUIRED = {
    "questions": "id area question metrics priority",
    "papers": "id arxiv_id version title url retrieved_on retrieval_method review_depth question_ids",
    "techniques": "id paper_id question_ids name layer input output source status kind implementation_readiness when_to_use cost_latency local_evidence limits",
    "results": "id paper_id technique_id benchmark finding metrics evidence_kind source verification power",
    "limitations": "id paper_id result_id limitation kind source",
    "artifacts": "id paper_id type url version availability license code_revision",
    "architectures": "id type technique_ids claim_status question_ids",
    "relationships": "id from to type hypothesis status",
    "experiments": "id question_ids title hypothesis technique_ids baseline design metrics acceptance stop status run_ids",
    "discoveries": "id retrieved_on retrieval_method question candidate_arxiv_ids reviewed_paper_ids status",
    "runs": "id experiment_id status",
    "preregistrations": "id experiment_id registered_at registration_kind hypothesis primary_metric baseline heldout_split success_threshold analysis_plan protocol_path frozen_hash",
    "replications": "id experiment_id original_experiment_id original_run_id verdict audited_at checks evidence",
    "frontier_points": "id family experiment_id run_id label quality_metric quality_value quality_direction cost_metric cost_value cost_unit cost_kind",
}
# Fields with specifically typed cross-record references. Additional keys are allowed.
REFS = {
    "papers": {"question_ids": ("questions", True)},
    "techniques": {"paper_id": ("papers", False), "question_ids": ("questions", True)},
    "results": {"paper_id": ("papers", False), "technique_id": ("techniques", False)},
    "limitations": {"paper_id": ("papers", False), "result_id": ("results", False)},
    "artifacts": {"paper_id": ("papers", False)},
    "architectures": {"technique_ids": ("techniques", True), "question_ids": ("questions", True)},
    "relationships": {"from": ("techniques", False), "to": ("techniques", False)},
    "experiments": {"question_ids": ("questions", True), "technique_ids": ("techniques", True), "run_ids": ("runs", True)},
    "discoveries": {"reviewed_paper_ids": ("papers", True)},
    "runs": {"experiment_id": ("experiments", False)},
    "preregistrations": {"experiment_id": ("experiments", False)},
    "replications": {
        "experiment_id": ("experiments", False),
        "original_experiment_id": ("experiments", False),
        "original_run_id": ("runs", False),
    },
    "frontier_points": {"experiment_id": ("experiments", False), "run_id": ("runs", False)},
}
POWER = ("average_wall_w", "peak_wall_w", "idle_wall_w", "joules_per_accepted_task")
TECHNIQUE_LAYERS = frozenset({
    "measurement",
    "neural-backbone",
    "runtime",
    "orchestration",
    "routing",
    "memory",
    "learning",
    "search",
    "verification",
    "evaluation",
    "reasoning",
    "planning",
    "inference",
    "coordination",
    "architecture-search",
    "retrieval",
    "compression",
    "prompting",
})
TECHNIQUE_KINDS = frozenset({"technique", "benchmark"})
TECHNIQUE_STATUSES = frozenset({"candidate", "locally_tested"})


@dataclass(frozen=True)
class Record:
    kind: str
    loc: str
    data: dict


def unique_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key}")
        obj[key] = value
    return obj


def reject_constant(value):
    raise ValueError(f"non-JSON numeric constant: {value}")


def text(value):
    return isinstance(value, str) and bool(value.strip())


def finite_number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def finite_nonnegative(value):
    return finite_number(value) and value >= 0


def validate(root: Path):
    """Return (records, errors); do not modify input."""
    records = []
    index = {}
    errors = []

    def error(record, msg):
        errors.append(f"{record.loc}: {msg}")

    for kind, keys in REQUIRED.items():
        path = root / "data" / f"{kind}.jsonl"
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeError) as exc:
            errors.append(f"{path}: {exc}")
            continue
        for n, line in enumerate(lines, 1):
            loc = f"data/{kind}.jsonl:{n}"
            if not line.strip():
                errors.append(f"{loc}: empty JSONL row")
                continue
            try:
                row = json.loads(line, object_pairs_hook=unique_keys, parse_constant=reject_constant)
            except ValueError as exc:
                errors.append(f"{loc}: invalid JSON: {exc}")
                continue
            if not isinstance(row, dict):
                errors.append(f"{loc}: expected JSON object")
                continue
            rec = Record(kind, loc, row)
            records.append(rec)
            missing = sorted(set(keys.split()) - row.keys())
            if missing:
                error(rec, f"missing required keys: {', '.join(missing)}")
            identifier = row.get("id")
            if not text(identifier):
                error(rec, "id must be a nonempty string")
            elif identifier in index:
                error(rec, f"duplicate id {identifier!r}; first at {index[identifier].loc}")
            else:
                index[identifier] = rec

    def target(value):
        return index.get(value) if isinstance(value, str) else None

    versions = {}
    for rec in records:
        d = rec.data
        for key, (kind, many) in REFS.get(rec.kind, {}).items():
            val = d.get(key)
            if many and not isinstance(val, list):
                error(rec, f"{key} must be an array")
                continue
            refs = val if many else [val]
            seen = set()
            for ref in refs:
                if not text(ref):
                    error(rec, f"{key} must contain nonempty string IDs")
                    continue
                if ref in seen:
                    error(rec, f"{key} repeats {ref!r}")
                seen.add(ref)
                linked = target(ref)
                if linked is None:
                    error(rec, f"{key} references missing id {ref!r}")
                elif linked.kind != kind:
                    error(rec, f"{key} references {linked.kind}, expected {kind}: {ref!r}")

        if rec.kind in {"techniques", "results", "limitations"}:
            source = d.get("source")
            if not isinstance(source, dict) or not all(text(source.get(k)) for k in ("url", "locator")):
                error(rec, "source requires URL and locator")

        if rec.kind == "techniques":
            if d.get("layer") not in TECHNIQUE_LAYERS:
                error(rec, f"layer must be one of the controlled vocabulary, got {d.get('layer')!r}")
            if d.get("kind") not in TECHNIQUE_KINDS:
                error(rec, f"kind must be technique or benchmark, got {d.get('kind')!r}")
            if d.get("status") not in TECHNIQUE_STATUSES:
                error(rec, f"status must be candidate or locally_tested, got {d.get('status')!r}")
            if not text(d.get("implementation_readiness")):
                error(rec, "implementation_readiness must be a nonempty string")
            for key in ("when_to_use", "cost_latency", "limits"):
                if not text(d.get(key)):
                    error(rec, f"{key} must be a nonempty string")
            evidence = d.get("local_evidence")
            if not isinstance(evidence, list):
                error(rec, "local_evidence must be an array")
            else:
                seen = set()
                for ref in evidence:
                    if not text(ref):
                        error(rec, "local_evidence must contain nonempty string IDs")
                        continue
                    if ref in seen:
                        error(rec, f"local_evidence repeats {ref!r}")
                    seen.add(ref)
                    linked = target(ref)
                    if linked is None:
                        error(rec, f"local_evidence references missing id {ref!r}")
                    elif linked.kind not in {"experiments", "runs"}:
                        error(rec, f"local_evidence references {linked.kind}, expected experiments or runs: {ref!r}")
            if d.get("status") == "locally_tested" and not evidence:
                error(rec, "locally_tested technique needs local_evidence")
            if d.get("status") == "candidate" and evidence:
                error(rec, "candidate technique must not claim local_evidence")

        if rec.kind == "papers":
            arxiv = d.get("arxiv_id")
            version = d.get("version")
            if arxiv is not None and not text(arxiv):
                error(rec, "arxiv_id must be a string or null")
            if version is not None and not text(version):
                error(rec, "version must be a string or null")
            if text(arxiv) and (version is None or text(version)):
                pair = (arxiv, version)
                if pair in versions:
                    error(rec, f"duplicate arXiv revision {pair!r}; first at {versions[pair]}")
                else:
                    versions[pair] = rec.loc

        if rec.kind in {"results", "limitations"}:
            ref_key = "technique_id" if rec.kind == "results" else "result_id"
            linked = target(d.get(ref_key))
            if linked and linked.data.get("paper_id") != d.get("paper_id"):
                error(rec, f"{ref_key} belongs to a different paper")

        if rec.kind == "results":
            metrics = d.get("metrics")
            if not isinstance(metrics, list):
                error(rec, "metrics must be an array")
            else:
                for i, metric in enumerate(metrics):
                    if not isinstance(metric, dict) or not all(k in metric for k in ("metric", "value", "unit", "scope")):
                        error(rec, f"metrics[{i}] needs metric, value, unit and scope")
                    elif not all(text(metric[k]) for k in ("metric", "unit", "scope")):
                        error(rec, f"metrics[{i}] has invalid text fields")
                    elif metric["value"] is not None and not finite_number(metric["value"]):
                        error(rec, f"metrics[{i}].value must be finite numeric or null")
            power = d.get("power")
            if not isinstance(power, dict):
                error(rec, "power must be an object")
            else:
                for key in POWER:
                    if key not in power:
                        error(rec, f"power missing {key}")
                    elif power[key] is not None and not finite_nonnegative(power[key]):
                        error(rec, f"power.{key} must be nonnegative finite numeric or null")
                if any(power.get(k) is not None for k in POWER) and not text(power.get("measurement_boundary")):
                    error(rec, "reported power requires measurement boundary")

        if rec.kind == "architectures":
            kind = d.get("type")
            needed = ("layer", "input", "output") if kind == "component" else ("name", "flow") if kind == "candidate_system" else ()
            if not needed:
                error(rec, f"unknown architecture type {kind!r}")
            elif not all(text(d.get(k)) for k in needed):
                error(rec, f"{kind} requires {', '.join(needed)}")

        if rec.kind == "experiments":
            runs = d.get("run_ids")
            if isinstance(runs, list):
                if d.get("status") == "planned" and runs:
                    error(rec, "planned experiment has actual run references")
                for ref in runs:
                    linked = target(ref)
                    if linked and linked.data.get("experiment_id") != d.get("id"):
                        error(rec, f"run {ref!r} belongs to a different experiment")
        if rec.kind == "runs":
            if not text(d.get("status")) or d.get("status") == "planned":
                error(rec, "run status must describe actual execution, not a plan")
            linked = target(d.get("experiment_id"))
            run_ids = linked.data.get("run_ids") if linked else None
            if linked and (not isinstance(run_ids, list) or d.get("id") not in run_ids):
                error(rec, "run is not referenced by its experiment")
        if rec.kind == "preregistrations":
            if d.get("registration_kind") not in {"contemporaneous", "retrospective"}:
                error(rec, "registration_kind must be contemporaneous or retrospective")
        if rec.kind == "replications":
            if d.get("verdict") not in {"replicated", "partially", "failed"}:
                error(rec, "verdict must be replicated, partially, or failed")
            if not isinstance(d.get("checks"), dict):
                error(rec, "checks must be an object")
            if not isinstance(d.get("evidence"), list) or not d.get("evidence"):
                error(rec, "evidence must be a nonempty array")
        if rec.kind == "frontier_points":
            if d.get("quality_direction") not in {"higher", "lower"}:
                error(rec, "quality_direction must be higher or lower")
            if d.get("cost_kind") not in {"measured", "estimated", "unknown"}:
                error(rec, "cost_kind must be measured, estimated, or unknown")
            for key in ("quality_value", "cost_value"):
                value = d.get(key)
                if value is not None and not finite_number(value):
                    error(rec, f"{key} must be finite numeric or null")
            if d.get("cost_kind") != "unknown" and d.get("cost_value") is None:
                error(rec, "known cost_kind requires cost_value")

    return records, errors


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args(argv)
    records, errors = validate(args.root)
    if errors:
        print("\n".join(errors), file=sys.stderr)
        print(f"INVALID: {len(errors)} problem(s)", file=sys.stderr)
        return 1
    print(f"VALID: {len(records)} records across {len(REQUIRED)} ledger files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
