"""Run the five preregistered replication audits. Local CPU only."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(cmd, cwd=None, env=None, timeout=900):
    merged = os.environ.copy()
    if env:
        merged.update({k: v for k, v in env.items() if v is not None})
    started = time.perf_counter()
    proc = subprocess.run(cmd, cwd=cwd, env=merged, capture_output=True, text=True, timeout=timeout)
    return {
        "cmd": cmd,
        "returncode": proc.returncode,
        "seconds": time.perf_counter() - started,
        "stdout_tail": proc.stdout[-4000:],
        "stderr_tail": proc.stderr[-4000:],
    }


def write_json(path: Path, payload) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def lab_env() -> dict:
    return {
        "PYTHONPATH": os.pathsep.join(
            [p for p in (os.environ.get("LAB_PY", ""), str(ROOT), os.environ.get("PYTHONPATH", "")) if p]
        ),
        "OMP_NUM_THREADS": "1",
        "OPENBLAS_NUM_THREADS": "1",
        "MKL_NUM_THREADS": "1",
    }


def audit_x18(data: Path, work: Path, python: str) -> dict:
    out = work / "x18"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    dataset = data / "clinc" / "data_full.json"
    digest = sha256_file(dataset)
    source = json.loads(dataset.read_text(encoding="utf-8"))
    train = {normalize(row[0]) for row in source["train"]}
    val = {normalize(row[0]) for row in source["val"] + source["oos_val"]}
    test = {normalize(row[0]) for row in source["test"] + source["oos_test"]}
    leakage = {
        "train_test_overlap": len(train & test),
        "val_test_overlap": len(val & test),
        "train_val_overlap": len(train & val),
    }
    env = lab_env()
    seed_reports = {}
    original = json.loads((ROOT / "runs/X18-heldout-001/report.json").read_text())
    for seed in (42, 43, 44, 45, 46):
        cal = out / f"cal-{seed}"
        run_dir = out / f"run-{seed}"
        evaluator = ROOT / "benchmarks/clinc/evaluate.py"
        if seed != 42:
            patched = out / f"evaluate-seed-{seed}.py"
            patched.write_text(
                evaluator.read_text(encoding="utf-8").replace("random_state=42", f"random_state={seed}"),
                encoding="utf-8",
            )
            evaluator = patched
        cal_run = run(
            [python, str(evaluator), "calibrate", "--data", str(dataset), "--calibration", str(cal)],
            env=env,
            timeout=300,
        )
        test_run = run(
            [python, str(evaluator), "test", "--data", str(dataset), "--calibration", str(cal), "--out", str(run_dir)],
            env=env,
            timeout=300,
        )
        report = json.loads((run_dir / "report.json").read_text()) if (run_dir / "report.json").exists() else None
        seed_reports[str(seed)] = {"calibrate": cal_run, "test": test_run, "report": report}
        if seed == 42 and report:
            shutil.copy(cal / "calibration.json", out / "calibration.json")
            for pred in run_dir.glob("predictions-*.jsonl"):
                shutil.copy(pred, out / pred.name)
            shutil.copy(run_dir / "labels.json", out / "labels.json")
            shutil.copy(run_dir / "report.json", out / "report.json")
    verify = None
    if (out / "report.json").exists():
        verify = run(
            [python, str(ROOT / "benchmarks/clinc/verify.py"), "--data", str(dataset), "--run", str(out)],
            env=env,
        )
        if verify["returncode"] == 0:
            (out / "verification.json").write_text(verify["stdout_tail"], encoding="utf-8")
    seed42 = seed_reports["42"]["report"]
    match = False
    if seed42:
        match = True
        for mode in ("word", "wordchar"):
            for policy in ("always", "score", "score_gap"):
                for key in ("known_correct", "known_wrong", "known_accepted", "oos_accepted", "oos_rejected"):
                    if seed42["models"][mode][policy][key] != original["models"][mode][policy][key]:
                        match = False
    coverages = []
    for payload in seed_reports.values():
        report = payload["report"]
        if report:
            coverages.append(report["models"]["wordchar"]["score"]["known_coverage"])
    verdict = "failed"
    if match and leakage["train_test_overlap"] == 0 and digest == "36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0":
        verdict = "replicated"
    elif seed42 and leakage["train_test_overlap"] == 0:
        wc = seed42["models"]["wordchar"]["score"]["known_coverage"]
        w = seed42["models"]["word"]["score"]["known_coverage"]
        verdict = "partially" if wc > w else "failed"
    return {
        "dataset_sha256": digest,
        "dataset_hash_ok": digest == "36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0",
        "leakage": leakage,
        "seed42_integer_match": match,
        "wordchar_score_coverage_by_seed": {
            seed: (payload["report"] or {}).get("models", {}).get("wordchar", {}).get("score", {}).get("known_coverage")
            for seed, payload in seed_reports.items()
        },
        "coverage_min": min(coverages) if coverages else None,
        "coverage_max": max(coverages) if coverages else None,
        "verify_returncode": None if verify is None else verify["returncode"],
        "verdict": verdict,
        "seed_reports_ok": {seed: payload["test"]["returncode"] == 0 for seed, payload in seed_reports.items()},
        "seed42_report": seed42,
    }


def policy_counts(metrics: dict) -> dict:
    out = {}
    for mix, payload in metrics["mixes"].items():
        out[mix] = {
            "rich_calls": payload["rich_calls"],
            "correct": {name: payload["policies"][name]["correct"] for name in payload["policies"]},
        }
    out["excluded_ids"] = metrics["excluded_ids"]
    return out


def audit_x53(data: Path, work: Path, python: str) -> dict:
    out = work / "x53"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    train = data / "agnews" / "train.parquet"
    test = data / "agnews" / "test.parquet"
    hashes = {"train": sha256_file(train), "test": sha256_file(test)}
    env = lab_env()
    original_primary = json.loads((ROOT / "runs/X53-heldout-001/metrics.json").read_text())
    original_secondary = json.loads((ROOT / "runs/X53-heldout-001/secondary_metrics.json").read_text())
    seed_results = {}
    for seed in (53, 54, 55, 56, 57):
        seed_dir = out / f"seed-{seed}"
        primary_dir = seed_dir / "primary"
        secondary_dir = seed_dir / "secondary"
        primary_dir.mkdir(parents=True)
        evaluator = ROOT / "benchmarks/agnews_cascade/evaluate.py"
        if seed != 53:
            patched = seed_dir / "evaluate.py"
            patched.write_text(
                evaluator.read_text(encoding="utf-8").replace("random_state=53", f"random_state={seed}"),
                encoding="utf-8",
            )
            evaluator = patched
        train_run = run([python, str(evaluator), "train", str(train), str(primary_dir)], cwd=ROOT, env=env)
        test_run = run(
            [python, str(evaluator), "test", str(train), str(primary_dir), "--test", str(test)],
            cwd=ROOT,
            env=env,
        )
        secondary_dir.mkdir()
        for name in ("frozen.json", "cheap.npz", "rich.npz", "dev.jsonl.gz.b64"):
            src = primary_dir / name
            if src.exists():
                shutil.copy(src, secondary_dir / name)
        secondary_run = run(
            [
                python,
                str(evaluator),
                "test",
                str(train),
                str(secondary_dir),
                "--test",
                str(test),
                "--secondary",
            ],
            cwd=ROOT,
            env=env,
        )
        primary_metrics = json.loads((primary_dir / "metrics.json").read_text()) if (primary_dir / "metrics.json").exists() else None
        secondary_metrics = (
            json.loads((secondary_dir / "metrics.json").read_text()) if (secondary_dir / "metrics.json").exists() else None
        )
        seed_results[str(seed)] = {
            "train": train_run,
            "primary_test": test_run,
            "secondary_test": secondary_run,
            "primary": None if primary_metrics is None else policy_counts(primary_metrics),
            "secondary": None if secondary_metrics is None else policy_counts(secondary_metrics),
            "threshold": json.loads((primary_dir / "frozen.json").read_text()).get("threshold")
            if (primary_dir / "frozen.json").exists()
            else None,
        }
    verify_primary = run(
        [
            python,
            str(ROOT / "benchmarks/agnews_cascade/verify.py"),
            str(train),
            str(out / "seed-53" / "primary"),
            str(test),
        ],
        cwd=ROOT,
        env=env,
    )
    verify_secondary = run(
        [
            python,
            str(ROOT / "benchmarks/agnews_cascade/verify.py"),
            str(train),
            str(out / "seed-53" / "secondary"),
            str(test),
            "--secondary",
        ],
        cwd=ROOT,
        env=env,
    )
    seed53 = seed_results["53"]
    match = (
        seed53["primary"] == policy_counts(original_primary)
        and seed53["secondary"] == policy_counts(original_secondary)
    )
    verdict = "replicated" if match and hashes["train"].startswith("fc508d6d") and hashes["test"].startswith("71de87ec") else "failed"
    if not match and seed53["primary"] and seed53["secondary"]:
        # Keep the registered pass/fail pattern as a partial survival check.
        clean_gap = (seed53["primary"]["clean"]["correct"]["rich"] - seed53["primary"]["clean"]["correct"]["cheap"]) / 7598
        verdict = "partially" if clean_gap <= 0.005 and seed53["secondary"]["clean"]["correct"]["cascade"] >= seed53["secondary"]["clean"]["correct"]["rich"] - 1 else "failed"
    return {
        "hashes": hashes,
        "hash_ok": hashes
        == {
            "train": "fc508d6d9868594e3da960a8cfeb63ab5a4746598b93428c224397080c1f52ee",
            "test": "71de87ec66bc5737752a2502204dfa6d7fe9856ade3ea444dc6317789a4f13fb",
        },
        "seed53_integer_match": match,
        "seeds": {seed: {"primary": payload["primary"], "secondary": payload["secondary"], "threshold": payload["threshold"]} for seed, payload in seed_results.items()},
        "verify_primary": verify_primary["returncode"],
        "verify_secondary": verify_secondary["returncode"],
        "verdict": verdict,
    }


def logical_totals(summary: dict) -> dict:
    learned = summary["learned/one"]["logical"] + summary["learned/none"]["logical"]
    rule = summary["rule/one"]["logical"] + summary["rule/none"]["logical"]
    gate_acc = summary["gate/one"]["accepted"] + summary["gate/none"]["accepted"]
    gate_log = summary["gate/one"]["logical"] + summary["gate/none"]["logical"]
    return {"learned": learned, "rule": rule, "gate_accepted": gate_acc, "gate_logical": gate_log}


def audit_x61(data: Path, work: Path, python: str) -> dict:
    out = work / "x61"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    hashes = {split: sha256_file(data / "wikisql" / f"{split}.parquet") for split in ("train", "validation", "test")}
    expected = {
        "train": "f63bcb4475a01edc50c74f043adcb6e50e87bf07fcbeacd3f5d896e10fcae19b",
        "validation": "5570a066e243654b43f1d3725840cef69a9951a8c0ed6aedae8929df4a4110c4",
        "test": "a42db7189c6923d3c423051845df54502bb85f2af82c14c95cdbc18c80969a7e",
    }
    env = lab_env()
    seed_results = {}
    for seed in (61, 62, 63, 64, 65):
        seed_dir = out / f"seed-{seed}"
        seed_dir.mkdir()
        datafiles = seed_dir / "datafiles"
        datafiles.mkdir()
        for split in ("train", "validation", "test"):
            target = datafiles / f"{split}.parquet"
            if not target.exists():
                target.symlink_to((data / "wikisql" / f"{split}.parquet").resolve())
        model_src = ROOT / "benchmarks/wikisql/model.py"
        pkg = seed_dir / "benchmarks"
        if seed != 61:
            shutil.copytree(ROOT / "benchmarks/wikisql", pkg / "wikisql")
            (pkg / "__init__.py").write_text("", encoding="utf-8")
            text = (pkg / "wikisql" / "model.py").read_text(encoding="utf-8").replace("random_state=61", f"random_state={seed}")
            (pkg / "wikisql" / "model.py").write_text(text, encoding="utf-8")
            run_env = dict(env)
            run_env["PYTHONPATH"] = os.pathsep.join([str(seed_dir), env["PYTHONPATH"]])
        else:
            run_env = env
        fit = run([python, "-m", "benchmarks.wikisql.evaluate", "fit"], cwd=seed_dir, env=run_env, timeout=300)
        report_path = seed_dir / "report.json"
        test = run([python, "-m", "benchmarks.wikisql.evaluate", str(report_path)], cwd=seed_dir, env=run_env, timeout=300)
        verify = run(
            [python, "-m", "benchmarks.wikisql.verify", str(report_path), str(seed_dir / "verification.json")],
            cwd=seed_dir,
            env=run_env,
            timeout=300,
        )
        report = json.loads(report_path.read_text()) if report_path.exists() else None
        seed_results[str(seed)] = {
            "fit_ok": fit["returncode"] == 0,
            "test_ok": test["returncode"] == 0,
            "verify_ok": verify["returncode"] == 0,
            "counts": None if report is None else logical_totals(report["summary"]),
            "fit_stderr": fit["stderr_tail"],
            "test_stderr": test["stderr_tail"],
        }
    original_counts = {"learned": 2846, "rule": 2561, "gate_accepted": 1854, "gate_logical": 1638}
    match = seed_results["61"]["counts"] == original_counts
    verdict = "replicated" if match and hashes == expected else "failed"
    if not match and seed_results["61"]["counts"]:
        counts = seed_results["61"]["counts"]
        verdict = "partially" if counts["learned"] > counts["rule"] else "failed"
    return {
        "hashes": hashes,
        "hash_ok": hashes == expected,
        "seed61_integer_match": match,
        "seeds": {seed: payload["counts"] for seed, payload in seed_results.items()},
        "seed_ok": {seed: payload["test_ok"] and payload["verify_ok"] for seed, payload in seed_results.items()},
        "verdict": verdict,
        "debug": {seed: {"fit_stderr": payload["fit_stderr"], "test_stderr": payload["test_stderr"]} for seed, payload in seed_results.items()},
    }


def audit_x67(work: Path, python: str) -> dict:
    out = work / "x67"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    data = out / "maps"
    data.mkdir()
    env = lab_env()
    raw1 = out / "raw-1.json"
    eval1 = run([python, str(ROOT / "benchmarks/map_memory/evaluate.py"), str(data)], cwd=ROOT, env=env, timeout=180)
    raw1.write_text(eval1["stdout_tail"] if eval1["stdout_tail"].startswith("[") else "", encoding="utf-8")
    # evaluator prints the full JSON; capture properly
    proc = subprocess.run(
        [python, str(ROOT / "benchmarks/map_memory/evaluate.py"), str(data)],
        cwd=ROOT,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        timeout=180,
    )
    raw1.write_text(proc.stdout, encoding="utf-8")
    verify1 = run([python, str(ROOT / "benchmarks/map_memory/verify.py"), str(raw1), str(data)], cwd=ROOT, env=env)
    proc2 = subprocess.run(
        [python, str(ROOT / "benchmarks/map_memory/evaluate.py"), str(data)],
        cwd=ROOT,
        env={**os.environ, **env},
        capture_output=True,
        text=True,
        timeout=180,
    )
    raw2 = out / "raw-2.json"
    raw2.write_text(proc2.stdout, encoding="utf-8")
    original = json.loads((ROOT / "runs/X67-heldout-001/verification.json").read_text())
    verification = json.loads(verify1["stdout_tail"]) if verify1["returncode"] == 0 else None
    match = False
    hashes_ok = False
    if verification:
        match = (
            verification["verified_paths"] == original["verified_paths"]
            and verification["maps"][0]["prefix"]["128"] == original["maps"][0]["prefix"]["128"]
            and verification["maps"][1]["prefix"]["128"] == original["maps"][1]["prefix"]["128"]
            and verification["maps"][0]["first_breakeven"] == original["maps"][0]["first_breakeven"]
            and verification["maps"][1]["first_breakeven"] == original["maps"][1]["first_breakeven"]
        )
        hashes_ok = verification["maps"][0]["sources"] == original["maps"][0]["sources"] and verification["maps"][1]["sources"] == original["maps"][1]["sources"]
    repeat_match = False
    if raw1.exists() and raw2.exists() and raw1.read_text() and raw2.read_text():
        a = json.loads(raw1.read_text())
        b = json.loads(raw2.read_text())
        repeat_match = [row["manhattan"]["expansions"] for rec in a for row in rec["rows"]] == [
            row["manhattan"]["expansions"] for rec in b for row in rec["rows"]
        ]
    verdict = "replicated" if match and hashes_ok and verify1["returncode"] == 0 else "failed"
    if not match and verification and verification["maps"][0]["prefix"]["128"]["landmark"] < verification["maps"][0]["prefix"]["128"]["manhattan"]:
        verdict = "partially"
    write_json(out / "verification.json", verification or {"error": verify1})
    return {
        "eval_returncode": proc.returncode,
        "verify_returncode": verify1["returncode"],
        "integer_match": match,
        "source_hashes_match": hashes_ok,
        "repeat_expansion_match": repeat_match,
        "verification": verification,
        "verdict": verdict,
        "eval_stderr": proc.stderr[-2000:],
        "verify_stderr": verify1["stderr_tail"],
    }


def headline_x31(summary: dict) -> dict:
    return {
        "ordinary_parseable": summary["ordinary"]["rows"] - summary["ordinary"].get("source_error", 0),
        "ordinary_label_match": summary["ordinary"]["polarity_free_label_match"],
        "ordinary_cheap_full": summary["ordinary"]["cheap_full_decided"],
        "hard_determinate": summary["hard"]["determinate"],
        "hard_cheap_full": summary["hard"]["cheap_full_decided"],
        "hard_text_label_match": summary.get("hard_text", {}).get("label_match")
        or summary.get("hard_text", {}).get("polarity_free_label_match"),
    }


def audit_x31(data: Path, work: Path, python: str) -> dict:
    out = work / "x31"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    slices = data / "ruletaker" / "slices"
    expected = json.loads((ROOT / "runs/X31-heldout-001/report.json").read_text())["manifest"]
    hashes = {name: sha256_file(slices / name) for name in expected}
    env = lab_env()
    eval1 = run(
        [python, str(ROOT / "benchmarks/external_logic/evaluate.py"), "--data", str(slices), "--out", str(out / "run")],
        cwd=ROOT,
        env=env,
        timeout=180,
    )
    verify1 = run(
        [python, str(ROOT / "benchmarks/external_logic/verify.py"), "--data", str(slices), "--run", str(out / "run")],
        cwd=ROOT,
        env=env,
        timeout=180,
    )
    eval2 = run(
        [python, str(ROOT / "benchmarks/external_logic/evaluate.py"), "--data", str(slices), "--out", str(out / "run-repeat")],
        cwd=ROOT,
        env=env,
        timeout=180,
    )
    summary = json.loads((out / "run" / "summary.json").read_text()) if (out / "run" / "summary.json").exists() else None
    original = json.loads((ROOT / "runs/X31-heldout-001/summary.json").read_text())
    counts = None if summary is None else headline_x31(summary)
    original_counts = headline_x31(original)
    match = counts == original_counts
    hashes_ok = hashes == expected
    verdict = "replicated" if match and hashes_ok and verify1["returncode"] == 0 else "failed"
    if not hashes_ok:
        verdict = "failed"
    elif not match and counts and counts["ordinary_label_match"] == counts["ordinary_parseable"]:
        verdict = "partially"
    return {
        "slice_hashes": hashes,
        "hashes_ok": hashes_ok,
        "counts": counts,
        "original_counts": original_counts,
        "integer_match": match,
        "eval_returncode": eval1["returncode"],
        "verify_returncode": verify1["returncode"],
        "repeat_returncode": eval2["returncode"],
        "verdict": verdict,
        "eval_stderr": eval1["stderr_tail"],
        "verify_stderr": verify1["stderr_tail"],
        "summary": summary,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data", type=Path, default=Path("/tmp/lab-data"))
    parser.add_argument("--work", type=Path, default=Path("/tmp/lab-repl"))
    parser.add_argument("--python", default=sys.executable)
    parser.add_argument("--only", choices=("x18", "x53", "x61", "x67", "x31", "all"), default="all")
    args = parser.parse_args()
    args.work.mkdir(parents=True, exist_ok=True)
    results = {"started_at": datetime.now(timezone.utc).isoformat()}
    mapping = {
        "x18": ("X82", lambda: audit_x18(args.data, args.work, args.python)),
        "x53": ("X83", lambda: audit_x53(args.data, args.work, args.python)),
        "x61": ("X84", lambda: audit_x61(args.data, args.work, args.python)),
        "x67": ("X85", lambda: audit_x67(args.work, args.python)),
        "x31": ("X86", lambda: audit_x31(args.data, args.work, args.python)),
    }
    keys = mapping if args.only == "all" else {args.only: mapping[args.only]}
    for key, (label, fn) in (mapping.items() if args.only == "all" else [(args.only, mapping[args.only])]):
        print("START", label, flush=True)
        payload = fn()
        results[label] = payload
        write_json(args.work / f"{label}.json", payload)
        print(label, payload.get("verdict"), flush=True)
    results["completed_at"] = datetime.now(timezone.utc).isoformat()
    write_json(args.work / "audit.json", results)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
