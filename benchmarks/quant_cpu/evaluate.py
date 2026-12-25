"""X79 CPU quantization comparison. Writes metrics; does not download weights."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import resource
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

MODELS = {
    "fp16": {
        "file": "qwen2.5-0.5b-instruct-fp16.gguf",
        "sha256": "8e0ae26000627ed62de0e78e41860af70094558b9d2913385c842a6aa06cf3fc",
        "bytes": 1266425696,
    },
    "q8_0": {
        "file": "qwen2.5-0.5b-instruct-q8_0.gguf",
        "sha256": "ca59ca7f13d0e15a8cfa77bd17e65d24f6844b554a7b6c12e07a5f89ff76844e",
        "bytes": 675710816,
    },
    "q4_k_m": {
        "file": "qwen2.5-0.5b-instruct-q4_k_m.gguf",
        "sha256": "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db",
        "bytes": 491400032,
    },
}
PPL_RE = re.compile(r"Final estimate: PPL = ([0-9.]+) \+/- ([0-9.]+)")
PPL_RE_ALT = re.compile(r"PPL\s*=\s*([0-9.]+)")


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def rapl_uj() -> int | None:
    path = Path("/sys/class/powercap/intel-rapl:0/energy_uj")
    if not path.exists():
        return None
    try:
        return int(path.read_text().strip())
    except OSError:
        return None


def parse_ppl(text: str) -> dict:
    match = PPL_RE.search(text)
    if match:
        return {"ppl": float(match.group(1)), "ppl_stderr": float(match.group(2))}
    matches = PPL_RE_ALT.findall(text)
    if matches:
        return {"ppl": float(matches[-1]), "ppl_stderr": None}
    raise ValueError("perplexity not found in log")


def run_logged(cmd: list[str], log_path: Path, env: dict) -> tuple[int, float, int]:
    start_rapl = rapl_uj()
    t0 = time.perf_counter()
    with log_path.open("w", encoding="utf-8") as log:
        proc = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT, env=env, check=False)
    elapsed = time.perf_counter() - t0
    end_rapl = rapl_uj()
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    rss_kb = int(usage.ru_maxrss)
    rapl_delta = None
    if start_rapl is not None and end_rapl is not None and end_rapl >= start_rapl:
        rapl_delta = end_rapl - start_rapl
    return proc.returncode, elapsed, rss_kb, rapl_delta


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--chunks", type=int, default=8)
    parser.add_argument("--threads", type=int, default=4)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    lib = str(args.runtime.resolve())
    env["LD_LIBRARY_PATH"] = lib + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    corpus_sha = sha256_file(args.corpus)
    report = {
        "started_at": datetime.now(timezone.utc).isoformat(),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "corpus": str(args.corpus),
        "corpus_sha256": corpus_sha,
        "chunks": args.chunks,
        "threads": args.threads,
        "wall_power_w": None,
        "total_energy_j": None,
        "energy_note": "Wall joules unknown. RAPL, if present, is chip telemetry and is not wall energy.",
        "models": {},
    }
    perplexity = args.runtime / "llama-perplexity"
    bench = args.runtime / "llama-bench"
    for name, spec in MODELS.items():
        path = args.models / spec["file"]
        digest = sha256_file(path)
        if digest != spec["sha256"] or path.stat().st_size != spec["bytes"]:
            raise SystemExit(f"hash/size mismatch for {name}")
        ppl_log = args.out / f"{name}-perplexity.log"
        cmd = [
            str(perplexity),
            "-m",
            str(path),
            "-f",
            str(args.corpus),
            "--chunks",
            str(args.chunks),
            "-t",
            str(args.threads),
            "-ngl",
            "0",
        ]
        code, elapsed, rss_kb, rapl_delta = run_logged(cmd, ppl_log, env)
        if code != 0:
            raise SystemExit(f"perplexity failed for {name}: {code}")
        ppl = parse_ppl(ppl_log.read_text(encoding="utf-8", errors="replace"))
        bench_log = args.out / f"{name}-bench.json"
        bench_cmd = [
            str(bench),
            "-m",
            str(path),
            "-p",
            "128",
            "-n",
            "32",
            "-r",
            "3",
            "-t",
            str(args.threads),
            "-ngl",
            "0",
            "-o",
            "json",
        ]
        bcode, belapsed, brss, brapl = run_logged(bench_cmd, bench_log, env)
        if bcode != 0:
            raise SystemExit(f"bench failed for {name}: {bcode}")
        bench_text = bench_log.read_text(encoding="utf-8")
        start = bench_text.find("[")
        if start < 0:
            raise SystemExit(f"bench JSON missing for {name}")
        bench_rows = json.loads(bench_text[start:])
        report["models"][name] = {
            "path": spec["file"],
            "sha256": digest,
            "bytes": spec["bytes"],
            "perplexity": ppl,
            "perplexity_seconds": elapsed,
            "perplexity_peak_rss_kb": rss_kb,
            "perplexity_rapl_uj": rapl_delta,
            "bench_seconds": belapsed,
            "bench_peak_rss_kb": brss,
            "bench_rapl_uj": brapl,
            "bench": bench_rows,
        }
    # Repeat Q4 perplexity once for stability.
    q4 = args.models / MODELS["q4_k_m"]["file"]
    repeat_log = args.out / "q4_k_m-perplexity-repeat.log"
    cmd = [
        str(perplexity),
        "-m",
        str(q4),
        "-f",
        str(args.corpus),
        "--chunks",
        str(args.chunks),
        "-t",
        str(args.threads),
        "-ngl",
        "0",
    ]
    code, elapsed, rss_kb, rapl_delta = run_logged(cmd, repeat_log, env)
    if code != 0:
        raise SystemExit("q4 repeat failed")
    report["q4_k_m_repeat"] = {
        "perplexity": parse_ppl(repeat_log.read_text(encoding="utf-8", errors="replace")),
        "seconds": elapsed,
        "peak_rss_kb": rss_kb,
        "rapl_uj": rapl_delta,
    }
    fp16_ppl = report["models"]["fp16"]["perplexity"]["ppl"]
    decisions = {}
    for name in ("q8_0", "q4_k_m"):
        ppl = report["models"][name]["perplexity"]["ppl"]
        decisions[name] = {
            "ppl_ratio_vs_fp16": ppl / fp16_ppl,
            "quality_pass": ppl <= 1.05 * fp16_ppl,
            "bytes_smaller": report["models"][name]["bytes"] < report["models"]["fp16"]["bytes"],
        }
        decisions[name]["accepted"] = decisions[name]["quality_pass"] and decisions[name]["bytes_smaller"]
    report["decisions"] = decisions
    report["completed_at"] = datetime.now(timezone.utc).isoformat()
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in ("corpus_sha256", "decisions", "completed_at")}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
