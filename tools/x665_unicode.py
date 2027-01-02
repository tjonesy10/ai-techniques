"""Preregistered source-revision evaluation, constructed development artifacts."""
import argparse
import hashlib
import json
import re
import time
from pathlib import Path

DIGESTS = {
    "15.1.0": "443ee0524a775bf021777c296f5b591b5611c8aef6bc922887d27b0bc13892b5",
    "16.0.0": "f3907b395d410f1b97342292ca6bc83dd12eb4b205f2a0c48efdef99e517d7b0",
}
OLD, NEW = DIGESTS
MISSING = "No_Block"


def read_tables(directory):
    tables = {}
    for version, digest in DIGESTS.items():
        data = (Path(directory) / (version + ".txt")).read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            raise ValueError("source mismatch")
        lines = data.decode().splitlines()
        if lines[0] != f"# Blocks-{version}.txt" or lines[-1] != "# EOF":
            raise ValueError("invalid edition or incomplete text")
        blocks = []
        for line in lines:
            if not line or line.startswith("#"):
                continue
            m = re.fullmatch(r"([0-9A-F]+)\.\.([0-9A-F]+); (.+)", line)
            if m is None:
                raise ValueError("bad range")
            start, end = (int(m[i], 16) for i in (1, 2))
            if not (0 <= start <= end <= 0x10FFFF and start % 16 == 0 and end % 16 == 15
                    and (not blocks or blocks[-1][1] < start)):
                raise ValueError("bad bounds or overlap")
            blocks.append((start, end, m[3]))
        tables[version] = blocks
    return tables


def lookup(blocks, point):
    return next((name for lo, hi, name in blocks if lo <= point <= hi), MISSING)


def construct(tables):
    groups = {"stable": [], "new": []}
    for lo, hi, name in tables[NEW]:
        if lo in (0, 0x2EBF0):
            continue
        if (lo, hi, name) in tables[OLD]:
            groups["stable"].append(lo)
        elif not any(a <= hi and lo <= b for a, b, _ in tables[OLD]):
            groups["new"].append(lo)
    rows = []
    for stratum, points in groups.items():
        selected = sorted(points, key=lambda p: hashlib.sha256(f"{p:06X}".encode()).hexdigest())[:8]
        if len(selected) != 8:
            raise ValueError("insufficient distinct ranges")
        for point in selected:
            old, new = (lookup(tables[v], point) for v in DIGESTS)
            wrong_old, wrong_new = (new, old) if old != new else (MISSING, MISSING)
            for contract in ("exact", "flexible"):
                for recipe, version, value in [
                    ("old", OLD, old), ("new", NEW, new),
                    ("bad_old", OLD, wrong_old), ("bad_new", NEW, wrong_new),
                    ("missing", None, old), ("unknown", "17.0.0", old),
                ]:
                    rows.append(dict(stratum=stratum, point=point, contract=contract,
                                     recipe=recipe, citation=version, answer=value))
    return rows


def evaluate(row, tables, arm):
    if (set(row) != {"stratum","point","contract","recipe","citation","answer"}
            or type(row["point"]) is not int or not 0 <= row["point"] <= 0x10FFFF
            or row["contract"] not in ("exact", "flexible")
            or not isinstance(row["answer"], str)
            or (row["citation"] is not None and not isinstance(row["citation"], str))):
        return False
    allowed = (OLD,) if row["contract"] == "exact" else (OLD, NEW)
    correct = row["answer"] in {lookup(tables[v], row["point"]) for v in allowed}
    if arm == "answer":
        return correct
    citation = row["citation"]
    support = citation in tables and lookup(tables[citation], row["point"]) == row["answer"]
    if arm == "support":
        return correct and support
    if arm == "contract":
        return correct and support and citation in allowed
    raise ValueError("unknown arm")


def timed(fn):
    start, cpu = time.monotonic(), time.process_time()
    result = fn()
    return result, {"wall_s": time.monotonic()-start, "cpu_s": time.process_time()-cpu}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["construct", "score"])
    p.add_argument("sources", type=Path)
    p.add_argument("run", type=Path)
    args = p.parse_args()
    args.run.mkdir(parents=True, exist_ok=True)
    tables, parse_time = timed(lambda: read_tables(args.sources))
    if args.stage == "construct":
        rows, construct_time = timed(lambda: construct(tables))
        (args.run/"candidates.json").write_text(json.dumps(rows, indent=2)+"\n")
        (args.run/"construction.json").write_text(json.dumps({"parse":parse_time,"construct":construct_time,"digests":DIGESTS},indent=2)+"\n")
    else:
        rows = json.loads((args.run/"candidates.json").read_text())
        scores, timings = {}, {"parse":parse_time}
        for arm in ("answer", "support", "contract"):
            scores[arm], timings[arm] = timed(lambda: [evaluate(r,tables,arm) for r in rows])
        (args.run/"scores.json").write_text(json.dumps({"decisions":scores,"timings":timings},indent=2)+"\n")

if __name__ == "__main__":
    main()
