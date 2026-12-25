"""One-shot technique ledger normalization used by the 2026-12-25 cleanup."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

LAYER_MAP = {
    "neural-backbone": "neural-backbone",
    "measurement": "measurement",
    "verification": "verification",
    "orchestration": "orchestration",
    "memory": "memory",
    "routing": "routing",
    "reasoning": "reasoning",
    "learning-loop": "learning",
    "search-and-verification": "search",
    "evaluation": "evaluation",
    "model_architecture": "neural-backbone",
    "inference": "inference",
    "coordination": "coordination",
    "decision model": "evaluation",
    "runtime": "runtime",
    "symbolic-planning": "planning",
    "architecture-search": "architecture-search",
    "symbolic-learning": "learning",
    "planning": "planning",
    "model architecture": "neural-backbone",
    "semantic parsing and deterministic tool execution": "inference",
    "symbolic reasoning and creative compositional search": "search",
    "object-level symbolic induction and evolutionary program search": "search",
    "test-time learning and compression": "learning",
    "latent reasoning": "neural-backbone",
    "bounded neural working memory": "memory",
    "supervision and controlled skill learning": "learning",
    "evaluation and verification": "verification",
    "latent reasoning evaluation": "evaluation",
}

BENCHMARKS = {
    "T-svamp",
    "T-agnews",
    "T-snli",
    "T-clinc-oos",
    "T-locomo",
    "T-processbench",
    "T-dual-control",
}

READINESS = {
    "T-neuralese-recurrence": "Paper reviewed; no local training or recurrence experiment.",
    "T-neuralese-memory": "Paper reviewed; no local recurrent-memory experiment.",
    "T-iterated-distillation-amplification": "Paper reviewed; no local IDA training or result.",
    "T-latent-collapse-audit": "Paper reviewed; no local causal latent-channel audit.",
    "T-latent-continuity-audit": "Paper reviewed; no local quantized latent-channel control.",
    "T-clinc-oos": "Original public data pinned; X18 local CLINC150 holdout completed.",
    "T-arloop": "Pinned ARLoop/PreNormLoop checkpoints inspected; X42/X43 local CPU diagnostics completed. No power measurement.",
}


def load(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def dump(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def completed_evidence(experiments: list[dict], runs: list[dict]) -> dict[str, list[str]]:
    runs_by_exp = {}
    for run in runs:
        runs_by_exp.setdefault(run["experiment_id"], []).append(run)
    evidence = {}
    for experiment in experiments:
        if experiment.get("status") == "planned":
            continue
        completed_runs = [run["id"] for run in runs_by_exp.get(experiment["id"], []) if run.get("status") != "planned"]
        if not completed_runs and not experiment.get("run_ids"):
            continue
        refs = [experiment["id"], *completed_runs]
        for technique_id in experiment.get("technique_ids") or []:
            bucket = evidence.setdefault(technique_id, [])
            for ref in refs:
                if ref not in bucket:
                    bucket.append(ref)
    return evidence


def main() -> None:
    techniques = load(ROOT / "data" / "techniques.jsonl")
    experiments = load(ROOT / "data" / "experiments.jsonl")
    runs = load(ROOT / "data" / "runs.jsonl")
    evidence = completed_evidence(experiments, runs)
    out = []
    for row in techniques:
        layer = LAYER_MAP.get(row["layer"])
        if layer is None:
            raise SystemExit(f"unmapped layer {row['layer']!r} on {row['id']}")
        local = evidence.get(row["id"], [])
        readiness = READINESS.get(row["id"], row.get("implementation_readiness"))
        if not readiness:
            raise SystemExit(f"missing implementation_readiness for {row['id']}")
        updated = dict(row)
        updated["layer"] = layer
        updated["kind"] = "benchmark" if row["id"] in BENCHMARKS else "technique"
        updated["implementation_readiness"] = readiness
        updated["when_to_use"] = (
            f"Use when the task supplies {row['input']} and needs {row['output']}."
        )
        updated["cost_latency"] = (
            "Local cost and latency are recorded on linked runs when measured; otherwise unknown. "
            "Do not infer watts from source latency or model size."
        )
        updated["local_evidence"] = local
        updated["limits"] = (
            "Source claims are not independently reproduced unless a linked run says so. "
            "Narrow local tests do not establish general capability, authorization, or 20 W operation."
        )
        updated["status"] = "locally_tested" if local else "candidate"
        out.append(updated)
    dump(ROOT / "data" / "techniques.jsonl", out)
    print(f"normalized {len(out)} techniques")


if __name__ == "__main__":
    main()
