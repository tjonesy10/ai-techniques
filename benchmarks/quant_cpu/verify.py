"""Independent recount of X79 perplexity logs and the 1.05 threshold."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from benchmarks.quant_cpu.evaluate import MODELS, parse_ppl, sha256_file


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--corpus", type=Path, required=True)
    args = parser.parse_args()
    report = json.loads((args.run / "report.json").read_text(encoding="utf-8"))
    assert sha256_file(args.corpus) == report["corpus_sha256"]
    recount = {}
    for name, spec in MODELS.items():
        path = args.models / spec["file"]
        assert sha256_file(path) == spec["sha256"]
        ppl = parse_ppl((args.run / f"{name}-perplexity.log").read_text(encoding="utf-8", errors="replace"))
        assert ppl["ppl"] == report["models"][name]["perplexity"]["ppl"]
        recount[name] = ppl["ppl"]
    repeat = parse_ppl((args.run / "q4_k_m-perplexity-repeat.log").read_text(encoding="utf-8", errors="replace"))
    delta = abs(repeat["ppl"] - recount["q4_k_m"])
    fp16 = recount["fp16"]
    decisions = {}
    for name in ("q8_0", "q4_k_m"):
        decisions[name] = {
            "quality_pass": recount[name] <= 1.05 * fp16,
            "accepted": recount[name] <= 1.05 * fp16 and MODELS[name]["bytes"] < MODELS["fp16"]["bytes"],
        }
        assert decisions[name]["accepted"] == report["decisions"][name]["accepted"]
    out = {
        "recount_ppl": recount,
        "q4_repeat_ppl": repeat["ppl"],
        "q4_repeat_abs_delta": delta,
        "q4_repeat_stable": delta <= 0.05,
        "decisions": decisions,
        "wall_power_w": None,
        "total_energy_j": None,
    }
    (args.run / "verification.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
