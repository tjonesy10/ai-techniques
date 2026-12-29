"""Independent receipt scorer; intentionally does not import the synthesizer."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import string
import resource
import time


def sha(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()).hexdigest()


def endpoint(text, descriptor):
    family, index, side = descriptor
    if family == "abs":
        pos = index if index >= 0 else len(text)+1+index
        if not 0 <= pos <= len(text):
            raise IndexError
        return pos
    families = {
        "letters": string.ascii_letters, "digits": string.digits,
        "alnum": string.ascii_letters+string.digits,
        "upper": string.ascii_uppercase, "lower": string.ascii_lowercase,
    }
    def eligible(c):
        if family == "nonspace":
            return not c.isspace()
        if family == "punct":
            return c not in families["alnum"] and not c.isspace()
        return c in families[family]
    spans = []
    i = 0
    while i < len(text):
        if not eligible(text[i]):
            i += 1
            continue
        j = i+1
        while j < len(text) and eligible(text[j]):
            j += 1
        spans.append((i,j))
        i = j
    return spans[index][side]


def interpret(program, row):
    buffer = []
    try:
        for a in program:
            if a[0] == "lit":
                assert 1 <= len(a[1]) <= 8
                buffer.append(a[1])
                continue
            assert a[0] == "slice"
            field = row[a[1]]
            lo, hi = endpoint(field,a[2]), endpoint(field,a[3])
            if hi < lo:
                return None
            val = field[lo:hi]
            buffer.append(val if a[4]=="id" else val.upper() if a[4]=="upper" else val.lower())
    except IndexError:
        return None
    return "".join(buffer)


def audit_one(path, receipt):
    counts = Counter()
    examples = json.loads((path/"spec.json").read_text())["Examples"]
    rows = [(tuple(e["Input"]),e["Output"]) for e in examples]
    unique = sorted({r for r,_ in rows},key=lambda r:(sha(r),r))
    valid = (4 <= len(unique) <= 128
             and all(1 <= len(r) <= 4 and all(isinstance(x,str) and len(x)<=128 for x in r) for r in unique)
             and all(isinstance(y,str) for r,y in rows))
    if not valid:
        assert receipt.get("excluded") is True
        return Counter(excluded_tasks=1)
    assert not receipt.get("excluded")
    demos = [(r,next(y for rr,y in rows if rr==r)) for r in unique[:3]]
    test = [(r,y) for r,y in rows if r not in unique[:3]]
    assert receipt["demo_sha"] == sha(demos)
    assert receipt["test_input_sha"] == sha([r for r,y in test])
    counts.update(tasks=1,rows=len(test),duplicate_demo_rows=len(rows)-len(demos)-len(test))
    counts["fitted_single"] = bool(receipt["programs"]["single"])
    counts["fitted_composed"] = bool(receipt["programs"]["composed"])
    counts["conflicting_inputs"] = sum(len({y for rr,y in rows if rr==r})>1 for r in unique)
    for arm in ("constant","single","composed","agreement"):
        predictions = []
        ps = receipt["programs"].get(arm,[])
        for p in ps:
            assert len(p) <= (1 if arm=="single" else 4)
            assert all(interpret(p,r)==y for r,y in demos)
        assert len(ps) <= (8 if arm=="agreement" else 1)
        for r,y in test:
            values = [interpret(p,r) for p in ps]
            if arm=="constant":
                pred=demos[0][1]
            elif len(values) >= (2 if arm=="agreement" else 1) and all(v is not None and v==values[0] for v in values):
                pred=values[0]
            else:
                pred=None
            predictions.append(pred)
            label = "held" if pred is None else "correct" if pred==y else "wrong"
            counts[arm+"_"+label] += 1
        assert predictions == receipt["predictions"][arm]
        counts[arm+"_task_exact"] = int(counts[arm+"_correct"]==len(test))
    return counts


def run(root, cohort, receipt_path):
    t = time.process_time()
    receipts = json.loads(receipt_path.read_text())
    groups = {"BillingCode"} if cohort=="dev" else {"ShippingCode","FilePath","Product","Separator","Word","Number"}
    dirs = []
    for path in sorted((root/"Transformation.Text").iterdir()):
        if path.name.split(".")[0] not in groups:
            continue
        m = json.loads((path/"meta.json").read_text())
        if m.get("Synthetic") is True and m["Features"] and set(m["Features"]) <= {"Casing","Concatenation","Substring"}:
            dirs.append(path)
    assert [p.name for p in dirs]==[r["task"] for r in receipts]
    totals = Counter()
    controls = 0
    for path,r in zip(dirs,receipts):
        totals.update(audit_one(path,r))
        if not r.get("excluded"):
            for arm in ("constant","single","composed","agreement"):
                mutant = deepcopy(r)
                mutant["predictions"][arm][0] = "__CORRUPTED__" if r["predictions"][arm][0] != "__CORRUPTED__" else "__DIFFERENT__"
                try:
                    audit_one(path,mutant)
                except AssertionError:
                    controls += 1
                else:
                    raise AssertionError("accepted corrupted receipt")
    print(json.dumps({"counts":totals, "mutants_rejected":controls,"receipt_sha256":sha(receipts),
                      "cpu_s":time.process_time()-t,"rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},
                     sort_keys=True,indent=2))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("cohort",choices=("dev","test"))
    p.add_argument("receipts",type=Path)
    a=p.parse_args()
    run(a.root,a.cohort,a.receipts)
