"""Independent dense-map parser and recipe-based recount (no scorer import)."""
import hashlib
import json
import sys
import time
from collections import Counter
from pathlib import Path

OLD, NEW = "15.1.0", "16.0.0"
DIGEST = {OLD:"443ee0524a775bf021777c296f5b591b5611c8aef6bc922887d27b0bc13892b5",
          NEW:"f3907b395d410f1b97342292ca6bc83dd12eb4b205f2a0c48efdef99e517d7b0"}


def dense(path, version):
    data = path.read_bytes()
    assert hashlib.sha256(data).hexdigest() == DIGEST[version]
    points, ranges = {}, {}
    for raw in data.decode().splitlines():
        raw = raw.partition("#")[0].strip()
        if not raw:
            continue
        bounds, name = map(str.strip, raw.split(";"))
        lo, hi = map(lambda p:int(p,16),bounds.split(".."))
        assert lo not in ranges and 0 <= lo <= hi <= 0x10FFFF
        ranges[lo] = (hi,name)
        for p in range(lo,hi+1):
            assert p not in points
            points[p] = name
    return points,ranges


def audit(sources, run):
    start,cpu = time.monotonic(),time.process_time()
    a, ar = dense(sources/(OLD+".txt"),OLD)
    b, br = dense(sources/(NEW+".txt"),NEW)
    selected = {"stable":[], "new":[]}
    for lo,(hi,name) in br.items():
        if lo in (0,0x2EBF0):
            continue
        if ar.get(lo) == (hi,name):
            selected["stable"].append(lo)
        elif all(p not in a for p in range(lo,hi+1)):
            selected["new"].append(lo)
    for k in selected:
        selected[k] = sorted(selected[k],key=lambda p:hashlib.sha256(f"{p:06X}".encode()).hexdigest())[:8]
        assert len(selected[k]) == 8
    candidates = json.loads((run/"candidates.json").read_text())
    scores = json.loads((run/"scores.json").read_text())["decisions"]
    assert len(candidates) == 192 and all(len(s)==192 for s in scores.values())
    counts = {arm:Counter() for arm in scores}
    strata = {arm:Counter() for arm in scores}
    observed = set()
    for i,r in enumerate(candidates):
        point, recipe, contract = r["point"],r["recipe"],r["contract"]
        old,new = a.get(point,"No_Block"),b.get(point,"No_Block")
        assert point in selected[r["stratum"]]
        assert contract in ("exact","flexible")
        key = (point,contract,recipe)
        assert key not in observed
        observed.add(key)
        expected = {
            "old":(OLD,old), "new":(NEW,new),
            "bad_old":(OLD,new if old!=new else "No_Block"),
            "bad_new":(NEW,old if old!=new else "No_Block"),
            "missing":(None,old), "unknown":("17.0.0",old),
        }
        assert (r["citation"],r["answer"]) == expected[recipe]
        valid = recipe == "old" or (recipe == "new" and contract == "flexible")
        answer = r["answer"] == old or (contract == "flexible" and r["answer"] == new)
        support = recipe in ("old","new")
        expected_scores = {"answer":answer,"support":answer and support,"contract":valid}
        for arm,pred in expected_scores.items():
            assert scores[arm][i] is pred
            label = ("true_accept" if valid else "false_accept") if pred else ("false_hold" if valid else "true_hold")
            counts[arm][label]+=1
            strata[arm][r["stratum"]+"_"+contract+"_"+label]+=1
    assert len(observed)==192
    assert counts["contract"]["false_accept"]==counts["contract"]["false_hold"]==0
    assert strata["support"]["stable_exact_false_accept"]>=8
    assert strata["support"]["stable_flexible_false_hold"]==strata["support"]["new_flexible_false_hold"]==0
    return {"counts":counts,"strata":strata,"groups":selected,"qualification":True,
            "wall_s":time.monotonic()-start,"cpu_s":time.process_time()-cpu,
            "candidate_sha256":hashlib.sha256((run/"candidates.json").read_bytes()).hexdigest()}

if __name__ == "__main__":
    result = audit(Path(sys.argv[1]),Path(sys.argv[2]))
    print(json.dumps(result,indent=2))
