"""Independent recount of X78 output identity and median elapsed times."""
from __future__ import annotations

import argparse
import hashlib
import json
import statistics
from pathlib import Path


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", type=Path, required=True)
    parser.add_argument("--prompts", type=Path, required=True)
    args = parser.parse_args()
    report = json.loads((args.run / "report.json").read_text(encoding="utf-8"))
    digest = hashlib.sha256(args.prompts.read_bytes()).hexdigest()
    assert digest == report["prompt_file_sha256"]
    matches = 0
    base_medians = []
    spec_medians = []
    for row in report["rows"]:
        baseline = (args.run / f"{row['id']}-baseline.txt").read_text(encoding="utf-8")
        spec = (args.run / f"{row['id']}-spec.txt").read_text(encoding="utf-8")
        assert hashlib.sha256(baseline.encode()).hexdigest() == row["baseline_sha256"]
        assert hashlib.sha256(spec.encode()).hexdigest() == row["spec_sha256"]
        match = baseline == spec
        assert match == row["match"]
        matches += int(match)
        base_medians.append(statistics.median(row["baseline_seconds"]))
        spec_medians.append(statistics.median(row["spec_seconds"]))
    out = {
        "matches": matches,
        "n_prompts": len(report["rows"]),
        "baseline_median_seconds": statistics.median(base_medians),
        "spec_median_seconds": statistics.median(spec_medians),
        "quality_pass": matches == len(report["rows"]),
        "speed_pass": statistics.median(spec_medians) < statistics.median(base_medians),
    }
    out["accepted"] = out["quality_pass"] and out["speed_pass"]
    assert out["matches"] == report["matches"]
    assert out["accepted"] == report["accepted"]
    (args.run / "verification.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
