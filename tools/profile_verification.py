"""Measure the existing local verification commands; never grant merge authority.

Run with dependencies already installed. Structural-only mode is diagnostic,
not a substitute for the complete CI job. No network or test selection changes.
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STRUCTURAL = (
    ("corpus", "tools/validate_corpus.py"),
    ("resources", "tools/validate_resources.py"),
    ("preregistrations", "tools/validate_prereg.py"),
    ("findings", "tools/build_findings.py", "--check"),
    ("frontier", "tools/build_frontier.py", "--check"),
    ("site", "tools/build_site.py", "--check"),
    ("markdown", "tools/check_markdown_links.py"),
)
FULL = STRUCTURAL + (("unit", "-m", "unittest", "discover", "-s", "tests", "-v"),)


def profile(commands, root=ROOT, timeout=300):
    results = []
    for name, *args in commands:
        argv = [sys.executable, *args]
        start = time.monotonic()
        try:
            completed = subprocess.run(argv, cwd=root, timeout=timeout,
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            status = "passed" if completed.returncode == 0 else "failed"
            code = completed.returncode
            # Don't put output potentially containing sensitive data into a receipt.
        except subprocess.TimeoutExpired:
            status, code = "timeout", None
        except OSError:
            status, code = "launch_error", None
        results.append({"check": name, "argv": args, "status": status,
                        "exit_code": code, "wall_seconds": time.monotonic() - start})
        if status != "passed":
            break
    results.extend({"check": name, "argv": args, "status": "not_run",
                    "exit_code": None, "wall_seconds": None}
                   for name, *args in commands[len(results):])
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--structural-only", action="store_true")
    args = parser.parse_args()
    commands = STRUCTURAL if args.structural_only else FULL
    rev = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    dirty_before = bool(subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=ROOT, text=True))
    results = profile(commands)
    dirty_after = bool(subprocess.check_output(
        ["git", "status", "--porcelain"], cwd=ROOT, text=True))
    passed = all(result["status"] == "passed" for result in results)
    print(json.dumps({"head": rev, "dirty_before": dirty_before,
                      "dirty_after": dirty_after, "mode": "structural" if args.structural_only else "full",
                      "python": sys.version.split()[0], "checks": results,
                      "all_requested_passed": passed,
                      "merge_authority": False}, indent=2))
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
