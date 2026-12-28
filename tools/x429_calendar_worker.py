"""W4 typed daily evidence monitor; full and incremental arms share the contract."""
import argparse
import hashlib
import json
import resource
import time
from pathlib import Path

FILES = ("experiments", "runs", "preregistrations")


def canonical(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode()


def digest(obj):
    return hashlib.sha256(canonical(obj)).hexdigest()


def snapshot(root):
    raw, groups = {}, {}
    for kind in FILES:
        payload = (root / "data" / (kind + ".jsonl")).read_bytes()
        raw[kind] = hashlib.sha256(payload).hexdigest()
        seen = set()
        for line in payload.splitlines():
            row = json.loads(line)
            key = row["id"]
            if key in seen:
                raise ValueError(f"Duplicate {kind} ID: {key}")
            seen.add(key)
            xid = key if kind == "experiments" else row["experiment_id"]
            if xid == "X429":
                continue
            groups.setdefault(xid, {k: [] for k in FILES})[kind].append(row)
    for group in groups.values():
        for rows in group.values():
            rows.sort(key=lambda r: r["id"])
    return raw, groups


def project(group, fingerprint):
    exp = group["experiments"][0]
    runs = group["runs"]
    declared = sorted(exp.get("run_ids", []))
    actual = sorted(r["id"] for r in runs)
    return {
        "status": exp["status"], "declared": declared, "actual": actual,
        "completed": [r["id"] for r in runs if r["status"] == "completed"],
        "independent": [r["id"] for r in runs if r.get("verification_status") == "independent_outcome_check"],
        "prereg": [[r["id"], r["registration_kind"]] for r in group["preregistrations"]],
        "dangling": sorted(set(declared) - set(actual)),
        "undeclared": sorted(set(actual) - set(declared)), "digest": fingerprint,
    }


def summary(rows, previous):
    return {
        "experiments": len(rows),
        "completed_runs": sum(len(r["completed"]) for r in rows.values()),
        "explicit_independent_runs": sum(len(r["independent"]) for r in rows.values()),
        "missing_prereg": sorted(k for k, r in rows.items() if not r["prereg"]),
        "link_gaps": sorted(k for k, r in rows.items() if r["dangling"] or r["undeclared"]),
        "added": sorted(rows.keys() - previous.keys()),
        "removed": sorted(previous.keys() - rows.keys()),
        "changed": sorted(k for k in rows.keys() & previous.keys() if rows[k] != previous[k]),
    }


def construct(root, prior, incremental):
    file_hashes, groups = snapshot(root)
    rows, orphan_runs, orphan_prereg, recomputes = {}, [], [], 0
    for xid, group in sorted(groups.items()):
        if not group["experiments"]:
            orphan_runs.extend(r["id"] for r in group["runs"])
            orphan_prereg.extend(r["id"] for r in group["preregistrations"])
            continue
        fingerprint = digest(group)
        if incremental and prior.get(xid, {}).get("digest") == fingerprint:
            rows[xid] = prior[xid]
        else:
            rows[xid] = project(group, fingerprint)
            recomputes += 1
    report = {"file_hashes": file_hashes, "rows": rows,
              "orphan_runs": sorted(orphan_runs), "orphan_prereg": sorted(orphan_prereg),
              "summary": summary(rows, prior)}
    return report, recomputes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--previous", type=Path)
    parser.add_argument("--mode", choices=("full", "incremental"), required=True)
    args = parser.parse_args()
    start, cpu = time.monotonic(), time.process_time()
    prior = json.loads(args.previous.read_bytes())["report"]["rows"] if args.previous else {}
    report, recomputes = construct(args.root, prior, args.mode == "incremental")
    result = {"report": report, "recomputes": recomputes, "checkpoint_input_bytes": args.previous.stat().st_size if args.previous else 0,
              "report_bytes": len(canonical(report)), "cpu_s": time.process_time() - cpu,
              "wall_s": time.monotonic() - start, "peak_rss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    args.output.write_bytes(canonical(result) + b"\n")


if __name__ == "__main__":
    main()
