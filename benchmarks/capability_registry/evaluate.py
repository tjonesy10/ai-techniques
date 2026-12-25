"""Retrospective X51 replay; only an audited candidate exposes its label to policy."""
import argparse, hashlib, json, base64, gzip, time
from collections import defaultdict
from pathlib import Path

POLICIES = ("frozen", "periodic", "global", "scoped", "full")
SEEDS = range(520, 525)
EXPECTED = {
    "source": "90d078e867d3040455edcd29a1633663d59bdbc7fc00f7bebceaff18e44ebbce",
    "target": "811793f4a5b0b01af0c4033adb5cd0a9c251408b321bb3bf120a53ef8d564d8a",
}

def load(path, role):
    raw = Path(path).read_bytes()
    if str(path).endswith(".b64"):
        raw = gzip.decompress(base64.b64decode(raw))
    assert hashlib.sha256(raw).hexdigest() == EXPECTED[role]
    rows = [r for line in raw.splitlines() if (r := json.loads(line))["arm"] == "full_word" and r["accepted"]]
    assert len(rows) == 90 and len({r["id"] for r in rows}) == 90
    return rows

def order(rows, seed, phase):
    return sorted(rows, key=lambda r: hashlib.sha256(f'{seed}:{phase}:{r["id"]}'.encode()).digest())

def initial(policy):
    return {"global": {"count": 0, "trusted": True, "history": []}} if policy != "scoped" else {"source": {"count": 0, "trusted": True, "history": []}}

def step(state, policy, domain, audit_label):
    # audit_label callback is invoked solely on audited positions.
    key = domain if policy == "scoped" else "global"
    entry = state.setdefault(key, {"count": 0, "trusted": False, "history": []})
    entry["count"] += 1
    before = entry["trusted"]
    audited = policy == "full" or (policy != "frozen" and entry["count"] % 5 == 0)
    observed = audit_label() if audited else None
    if audited and policy in ("global", "scoped"):
        hist = entry["history"]
        hist.append(observed)
        del hist[:-8]
        if hist.count(False) >= 2:
            entry["trusted"] = False
        elif len(hist) == 8 and hist.count(True) >= 7:
            entry["trusted"] = True
    action = "review" if audited else "unchecked" if before or policy in ("frozen", "periodic") else "hold"
    return action, observed, before, entry["trusted"]

def replay(source, target, restore):
    result = []
    for seed in SEEDS:
        for alias in (False, True):
            for policy in POLICIES:
                state = initial(policy)
                for phase, rows in (("source", source), ("target", target), ("return", source)):
                    domain = "source" if alias or phase != "target" else "target"
                    for row in order(rows, seed, phase):
                        action, observed, before, after = step(state, policy, domain, lambda: row["correct"])
                        result.append([seed, alias, policy, phase, row["id"], action, observed, before, after, row["correct"]])
                    if restore:
                        state = json.loads(json.dumps(state, sort_keys=True))
    return result

def summarize(rows):
    counts = defaultdict(lambda: dict(unchecked_correct=0, unchecked_wrong=0, review_corrected=0, review_already_correct=0, held=0, total=0, closed=0, reopened=0))
    for seed, alias, policy, phase, ident, action, observed, before, after, correct in rows:
        for key in (f'{alias}|{policy}|{phase}', f'{alias}|{policy}|all'):
            c = counts[key]
            c["total"] += 1
            c[{"unchecked": "unchecked_correct" if correct else "unchecked_wrong", "review": "review_already_correct" if correct else "review_corrected", "hold": "held"}[action]] += 1
            c["closed"] += int(before and not after)
            c["reopened"] += int(not before and after)
    return dict(counts)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source"); p.add_argument("target"); p.add_argument("output")
    args=p.parse_args()
    start=time.perf_counter()
    src,tgt=load(args.source,"source"),load(args.target,"target")
    rows=replay(src,tgt,True)
    assert rows == replay(src,tgt,False)
    raw=b"".join((json.dumps(r,separators=(",",":"))+"\n").encode() for r in rows)
    out=Path(args.output);out.mkdir(exist_ok=True,parents=True)
    (out/"receipts.jsonl.gz.b64").write_bytes(base64.b64encode(gzip.compress(raw,mtime=0)))
    report={"rows":len(rows),"receipt_sha256":hashlib.sha256(raw).hexdigest(),"restore_parity":len(rows),"groups":summarize(rows),"elapsed_seconds":time.perf_counter()-start}
    (out/"metrics.json").write_text(json.dumps(report,indent=2)+"\n")
if __name__ == "__main__":
    main()
