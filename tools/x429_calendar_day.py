"""Capture one real W4 day from the checked-out upstream source; never backfill."""
import argparse
import datetime as dt
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
START = dt.date(2026, 12, 28)
END = dt.date(2027, 1, 4)
RUN = HERE / "runs/X429-calendar-001"
UTC = dt.timezone.utc


def git(*args):
    return subprocess.check_output(["git", "-C", str(HERE), *args])


def stamp():
    return dt.datetime.now(UTC)


def capture():
    observed = stamp()
    date = observed.date()
    if not START <= date <= END or not dt.time(7, 30) <= observed.time() <= dt.time(11, 30):
        raise ValueError("outside frozen observation window; no backfill")
    RUN.mkdir(parents=True, exist_ok=True)
    output = RUN / f"{date}.json"
    if output.exists():
        raise FileExistsError(f"day already accepted: {date}")
    prior_paths = sorted(p for p in RUN.glob("20??-??-??.json") if p.name < output.name)
    if date == END and prior_paths:
        first = dt.datetime.fromisoformat(json.loads(prior_paths[0].read_text())["observed_at"])
        if observed - first < dt.timedelta(hours=168):
            raise ValueError("closing observation not yet seven elapsed days")
    previous = prior_paths[-1] if prior_paths else None
    commit = git("rev-parse", "HEAD").decode().strip()
    remote = git("ls-remote", "origin", "refs/heads/main").decode().split()[0]
    if commit != remote:
        raise ValueError("source is not current upstream main")
    expected_hashes = {}
    for kind in ("experiments", "runs", "preregistrations"):
        path = f"data/{kind}.jsonl"
        expected = git("show", f"{commit}:{path}")
        if expected != (HERE / path).read_bytes():
            raise ValueError("source differs from pinned commit")
        expected_hashes[kind] = hashlib.sha256(expected).hexdigest()
    flags = ["--previous", str(previous)] if previous else []
    with tempfile.TemporaryDirectory() as temp:
        d = Path(temp)
        products = {}
        for mode in ("full", "incremental", "repeat"):
            candidate = mode != "full"
            dest = d / f"{mode}.json"
            began = time.monotonic()
            child = subprocess.Popen([sys.executable, str(HERE / "tools/x429_calendar_worker.py"), str(HERE), str(dest),
                            "--mode", "incremental" if candidate else "full", *flags])
            _, status, usage = os.wait4(child.pid, 0)
            child.returncode = os.waitstatus_to_exitcode(status)
            elapsed = time.monotonic() - began
            if child.returncode:
                raise RuntimeError(f"{mode} exit {child.returncode}")
            data = json.loads(dest.read_text())
            data["process"] = {"cpu_s": usage.ru_utime + usage.ru_stime, "wall_s": elapsed, "peak_rss_kib": usage.ru_maxrss,
                               "output_bytes": dest.stat().st_size}
            products[mode] = data
        audit = json.loads(subprocess.check_output([sys.executable, str(HERE / "tools/x429_calendar_audit.py"),
                    str(HERE), str(d / "incremental.json"), str(d / "full.json"), *flags]))
        report = products["incremental"]["report"]
        if products["repeat"]["report"] != report or report["file_hashes"] != expected_hashes:
            raise ValueError("repeat or source identity mismatch")
        costs = {k: {a: v for a, v in data.items() if a != "report"} for k, data in products.items()}
        record = {"observed_at": observed.isoformat(), "completed_at": stamp().isoformat(),
                  "source_commit": commit, "previous_receipt": previous.name if previous else None,
                  "previous_receipt_sha256": hashlib.sha256(previous.read_bytes()).hexdigest() if previous else None,
                  "report": report, "costs": costs, "audit": audit, "exact_repeat": True,
                  "conflicting_write_rejected": True}
        payload = (json.dumps(record, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()
        with output.open("xb") as f:
            f.write(payload)
        try:
            with output.open("xb") as f:
                f.write(b"conflicting")
        except FileExistsError:
            pass
        else:
            raise AssertionError("overwrite allowed")
        if output.read_bytes() != payload:
            raise AssertionError("receipt changed")
        print(json.dumps({"path": str(output), "date": str(date), "observed_at": record["observed_at"],
                          "source_commit": commit, "summary": {k: len(v) if isinstance(v, list) else v for k, v in report["summary"].items()},
                          "costs": costs, "audit": audit}))


if __name__ == "__main__":
    capture()
