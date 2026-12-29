"""Outcome-blind SWE-Decision cohort admission. Does not read label columns."""
import argparse
import collections
import hashlib
import gzip
import json
import re
import unicodedata
from pathlib import Path

import pyarrow.parquet as pq

COLUMNS = ["id", "task", "split", "env"]
GROUP_MIN = 128
CAPS = {"train": 4096, "validation": 1024, "matched": 1024, "shifted": 1024}
# RouterEval prompts vary: A., A), (A), and unlabelled bodies.
ENV = re.compile(r"^Question to route\s*\nSubject:\s*([^\n]+)\n\s*(.+)$", re.S)
CHOICE = re.compile(r"^\s*(?:\(([A-Z])\)|([A-Z])[.)])\s+(.+)$")
TRAILING = re.compile(r"\n\s*Answer:\s*$", re.I)
LABEL_HEADER = re.compile(r"\n\s*(?:Options|Choices):\s*$", re.I)


def digest(x):
    return hashlib.sha256(x.encode()).hexdigest()


def normalize_text(t):
    return " ".join(unicodedata.normalize("NFKC", t).casefold().split())


def canonical_question(body):
    """Remove presentation-only labels for contiguous, sequential choice lists.

    Unparsed/free-text prompts stay exact-normalized, not claimed invariant.
    The conservative stem-only key is separately used to block overlapping
    cohorts and prevent aliases with changed options from crossing splits.
    """
    body = TRAILING.sub("", body).strip()
    lines = body.splitlines()
    for start in range(len(lines)):
        m = CHOICE.fullmatch(lines[start])
        if not m or (m[1] or m[2]) != "A":
            continue
        options = []
        for line in lines[start:]:
            n = CHOICE.fullmatch(line)
            if n:
                if (n[1] or n[2]) != chr(ord("A") + len(options)):
                    options = []
                    break
                options.append(n[3])
            elif options:
                options[-1] += "\n" + line
        if len(options) >= 2:
            stem = normalize_text(LABEL_HEADER.sub("", "\n".join(lines[:start])).strip())
            if not stem:
                continue
            choices = sorted(normalize_text(c) for c in options)
            return stem, json.dumps([stem, choices], ensure_ascii=False), True
    stem = normalize_text(body)
    return stem, stem, False


def load_cohorts(selection, root):
    buckets = {k: collections.defaultdict(list) for k in CAPS}
    reports = []
    all_ids = set()
    for f in selection["shards"]:
        file = root / f["split"] / Path(f["path"]).name
        if file.stat().st_size != f["bytes"] or hashlib.sha256(file.read_bytes()).hexdigest() != f["sha256"]:
            raise ValueError(f"source digest mismatch {f['path']}")
        arm = f["arm"] if f["split"] == "test" else f["split"]
        report = collections.Counter()
        subjects = set()
        for batch in pq.ParquetFile(file).iter_batches(batch_size=4096, columns=COLUMNS):
            for row in batch.to_pylist():
                report["rows"] += 1
                if row["task"] != "routing" or row["split"] != f["split"] or row["id"] in all_ids:
                    raise ValueError("wrong task/split or duplicate source ID")
                all_ids.add(row["id"])
                m = ENV.fullmatch(row["env"])
                if not m:
                    report["bad_env"] += 1
                    continue
                subject = normalize_text(m[1])
                subjects.add(subject)
                stem, full, parsed = canonical_question(m[2])
                if not stem:
                    report["empty"] += 1
                    continue
                report["structured_choices" if parsed else "raw_body"] += 1
                # Deliberately group by stem even when choices differ.
                # Prevent exact stem variants crossing train/test.
                key = digest(stem)
                entry = {"id": row["id"], "path": f["path"], "cluster": f["cluster"],
                         "group": key, "question": digest(full), "subject": subject}
                buckets[arm][key].append(entry)
        if report["rows"] != f["rows"]:
            raise ValueError("source row count mismatch")
        reports.append({"path": f["path"], "arm": arm, "counts": dict(report),
                        "subjects": sorted(subjects)})
    raw_counts = {k: len(v) for k,v in buckets.items()}
    # Strongest novelty cohort first; group overlaps are dropped, not assigned
    # to another split. Fit/cal must not share underlying question.
    seen = set()
    selected = {}
    cross = {}
    for arm in ("shifted", "matched", "validation", "train"):
        groups = buckets[arm]
        elig = set(groups) - seen
        cross[arm] = len(groups) - len(elig)
        seen.update(groups)
        keys = sorted(elig, key=lambda k: digest(f"X501-v1|group|{arm}|{k}"))[:CAPS[arm]]
        selected[arm] = [
            min(groups[k], key=lambda r: digest("X501-v1|row|" + r["id"]))
            for k in keys
        ]
    # Separate calibration from model selection before looking at labels.
    val = sorted(selected["validation"], key=lambda r: digest("X501-v1|val|" + r["group"]))
    cal = val[::2]
    tune = val[1::2]
    report = {"source_rows": sum(r["counts"]["rows"] for r in reports),
              "raw_groups": raw_counts, "cross_group_excluded": cross,
              "selected_groups": {k: len(v) for k,v in selected.items()},
              "calibration_groups": len(cal), "tuning_groups": len(tune),
              "selected_cluster_counts": {k: dict(collections.Counter(r["cluster"] for r in v))
                                           for k,v in selected.items()},
              "shards": reports}
    report["admitted"] = (
        all(len(selected[k]) >= GROUP_MIN for k in ("validation", "matched", "shifted"))
        and len(selected["train"]) >= GROUP_MIN
        and all(len(report["selected_cluster_counts"][k]) >= 4 for k in ("matched", "shifted"))
        and len(cal) >= 64 and len(tune) >= 64
    )
    report["limitations"] = ["Exact normalized stem grouping only; near-duplicate and history overlap audit remains required before any fitted experiment.", "No gold/target columns read; source-only admission is not outcome evaluation."]
    return report, {**selected, "calibration":cal, "tuning":tune}


if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("selection",type=Path)
    p.add_argument("source_root",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    s=json.loads(a.selection.read_text())
    report, rows=load_cohorts(s,a.source_root)
    a.out.mkdir(exist_ok=True, parents=True)
    # Durable outputs contain only digests, opaque publisher IDs and counts;
    # no verbatim question text, target probability distribution, or gold.
    (a.out/"source-audit.json").write_text(json.dumps(report,indent=2)+"\n")
    (a.out/"cohorts.json.gz").write_bytes(gzip.compress(json.dumps(rows,separators=(",",":")).encode(), mtime=0))
    print(json.dumps({k:v for k,v in report.items() if k!="shards"},indent=2))
