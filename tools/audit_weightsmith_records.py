"""Retrospective audit of pinned author-reported outcomes; no upstream code execution."""
import csv
import hashlib
import json
import statistics
import sys
from pathlib import Path

def read(root, path, sha):
    data = (root / path).read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError(f"source digest mismatch: {path}")
    return list(csv.DictReader(data.decode("utf-8").splitlines()))

def audit(root):
    rows = read(root, "runs/2026-12-26-teachers/arc/credits.csv",
                "8b9152d94949196acc82b4239c621bb697d124b4f0d21451db26c14fca329332")
    out = {}
    for split, expected in (("easy", 2225), ("hard", 1110), ("open", 498)):
        rs = [r for r in rows if r["split"] == split]
        assert len(rs) == len({r["index"] for r in rs}) == expected
        for arm, prefix in (("program-opus", "matched-"), ("hybrid16-opus", "restart16-")):
            a = [float(r[arm]) for r in rs]
            b = [float(r[k]) for r in rs for k in r if k.startswith(prefix)]
            assert len(b) == 5 * expected and all(0 <= x <= 1 for x in a+b)
            out[f"{split}/{arm}"] = dict(n=expected, unique=sum(x == 1 for x in a),
                shared_pct=100*statistics.mean(a), unique_pct=100*statistics.mean(x == 1 for x in a),
                control_shared_pct=100*statistics.mean(b), control_unique_pct=100*statistics.mean(x == 1 for x in b))
    assert out["easy/program-opus"]["unique"] == 568
    assert out["easy/hybrid16-opus"]["unique"] == 808
    sudoku = read(root, "runs/2026-12-26-replication/sudoku/results.csv",
                  "ddebd75acc5960c5cc804bee70c4530e162936158d6966fe66621a2723ec8d29")
    assert len(sudoku) == len({r["row"] for r in sudoku}) == 2048
    counts = {k: sum(int(r[k]) for r in sudoku) for k in
              ("published", "no_undo", "run1", "run2", "unfinished3", "adam77", "adam78", "adam79")}
    assert counts == dict(published=2048, no_undo=369, run1=770, run2=770,
                          unfinished3=770, adam77=0, adam78=0, adam79=0)
    assert all(r["run1"] == r["run2"] for r in sudoku)
    return {"arc": out, "sudoku": counts}

if __name__ == "__main__":
    print(json.dumps(audit(Path(sys.argv[1])), indent=2))
