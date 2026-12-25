"""X78 speculative decoding versus FP16 greedy decode."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path

TARGET_SHA = "8e0ae26000627ed62de0e78e41860af70094558b9d2913385c842a6aa06cf3fc"
DRAFT_SHA = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def generate(cli: Path, model: Path, prompt: str, n_predict: int, threads: int, env: dict, draft: Path | None) -> tuple[str, float, str]:
    cmd = [
        str(cli),
        "-m",
        str(model),
        "-p",
        prompt,
        "-n",
        str(n_predict),
        "-t",
        str(threads),
        "-ngl",
        "0",
        "--temp",
        "0",
        "--seed",
        "78",
        "-st",
        "--no-display-prompt",
        "--simple-io",
    ]
    if draft is not None:
        cmd.extend(["-md", str(draft), "--spec-type", "draft-simple", "--spec-draft-n-max", "4"])
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, env=env, check=False)
    elapsed = time.perf_counter() - t0
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr[-2000:] or proc.stdout[-2000:])
    text = extract_completion(proc.stdout, prompt)
    return text, elapsed, proc.stderr


def extract_completion(stdout: str, prompt: str) -> str:
    marker = "> " + prompt
    if marker not in stdout:
        raise RuntimeError("prompt marker missing from llama-cli output")
    after = stdout.split(marker, 1)[1]
    if "[ Prompt:" in after:
        after = after.split("[ Prompt:", 1)[0]
    return after.strip()


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runtime", type=Path, required=True)
    parser.add_argument("--target", type=Path, required=True)
    parser.add_argument("--draft", type=Path, required=True)
    parser.add_argument("--prompts", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--n-predict", type=int, default=48)
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--reps", type=int, default=3)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    if sha256_file(args.target) != TARGET_SHA:
        raise SystemExit("target hash mismatch")
    if sha256_file(args.draft) != DRAFT_SHA:
        raise SystemExit("draft hash mismatch")
    started_at = datetime.now(timezone.utc).isoformat()
    prompts = json.loads(args.prompts.read_text(encoding="utf-8"))
    env = os.environ.copy()
    lib = str(args.runtime.resolve())
    env["LD_LIBRARY_PATH"] = lib + (":" + env["LD_LIBRARY_PATH"] if env.get("LD_LIBRARY_PATH") else "")
    cli = args.runtime / "llama-cli"
    rows = []
    for item in prompts:
        prompt = item["prompt"]
        baseline_text, _, _ = generate(cli, args.target, prompt, args.n_predict, args.threads, env, None)
        spec_text, _, spec_err = generate(cli, args.target, prompt, args.n_predict, args.threads, env, args.draft)
        base_times = []
        spec_times = []
        for rep in range(args.reps):
            order = ("base", "spec") if rep % 2 == 0 else ("spec", "base")
            for kind in order:
                if kind == "base":
                    text, elapsed, _ = generate(cli, args.target, prompt, args.n_predict, args.threads, env, None)
                    if text != baseline_text:
                        raise RuntimeError(f"baseline nondeterminism on {item['id']}")
                    base_times.append(elapsed)
                else:
                    text, elapsed, _ = generate(cli, args.target, prompt, args.n_predict, args.threads, env, args.draft)
                    if text != spec_text:
                        raise RuntimeError(f"speculative nondeterminism on {item['id']}")
                    spec_times.append(elapsed)
        rows.append(
            {
                "id": item["id"],
                "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                "match": baseline_text == spec_text,
                "baseline_sha256": hashlib.sha256(baseline_text.encode()).hexdigest(),
                "spec_sha256": hashlib.sha256(spec_text.encode()).hexdigest(),
                "baseline_seconds": base_times,
                "spec_seconds": spec_times,
                "baseline_median": statistics.median(base_times),
                "spec_median": statistics.median(spec_times),
                "spec_stderr_tail": spec_err[-500:],
            }
        )
        (args.out / f"{item['id']}-baseline.txt").write_text(baseline_text, encoding="utf-8")
        (args.out / f"{item['id']}-spec.txt").write_text(spec_text, encoding="utf-8")
    matches = sum(1 for row in rows if row["match"])
    base_med = statistics.median(row["baseline_median"] for row in rows)
    spec_med = statistics.median(row["spec_median"] for row in rows)
    report = {
        "started_at": started_at,
        "python": platform.python_version(),
        "platform": platform.platform(),
        "prompt_file_sha256": sha256_file(args.prompts),
        "n_prompts": len(rows),
        "matches": matches,
        "baseline_median_seconds": base_med,
        "spec_median_seconds": spec_med,
        "quality_pass": matches == len(rows),
        "speed_pass": spec_med < base_med,
        "accepted": matches == len(rows) and spec_med < base_med,
        "wall_power_w": None,
        "total_energy_j": None,
        "rows": rows,
        "completed_at": datetime.now(timezone.utc).isoformat(),
    }
    (args.out / "report.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: report[k] for k in report if k != "rows"}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
