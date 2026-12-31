"""Independent scalar-equivalent reference for X560; no candidate functions."""
import json
import math
import sys
from pathlib import Path

import numpy as np
from tools.x560_loop_attention import fixtures, ARMS


def reference(k, v, q):
    s = np.sum(k * q, axis=1) / np.sqrt(k.shape[1])
    w = np.exp(s - np.max(s))
    return np.sum(w[:, None] * v, axis=0) / math.fsum(w)


def chunk_stats(k, v, q):
    scores = np.sum(k * q, axis=1) / np.sqrt(k.shape[1])
    peak = max(scores)
    ex = np.exp(scores - peak)
    total = math.fsum(ex)
    w = ex / total
    return (float(peak + math.log(total)),
            np.sum(w[:, None] * v, axis=0),
            np.sum(w[:, None] * k, axis=0) / np.sqrt(k.shape[1]))


def verify_decision(row, expected):
    return row["decision"] == int(np.argmax(expected))


def audit(result):
    totals = {arm: {"correct": 0, "fallback": 0, "row_visits": 0, "summary_bytes": 0} for arm in ARMS}
    strata = {}
    gates = [True] * 6
    worst = 0.
    mutants = 0
    expected_ids = set()
    for name, k, v, qs in fixtures():
        expected_ids.add(name)
        parts = result["trace"][name]
        gates[0] &= set(parts) == set(ARMS)
        groups = np.array_split(np.arange(len(k)-16), 16)
        r = [np.max(np.sqrt(np.sum((k[c]-np.sum(k[c],axis=0)/len(c))**2,axis=1))) for c in groups]
        d = k.shape[1]
        for i, q in enumerate(qs):
            ref = reference(k, v, q)
            refreshed = i in (0,4,8)
            if refreshed:
                old_q = q.copy()
                old = [chunk_stats(k[c], v[c], q) for c in groups]
                stale = ref.copy()
                app = ref
                bound = 0.
                extra = len(k) + (2*(len(k)-16) if i == 0 else 0)
            else:
                delta = q-old_q
                # Recompute every predicted mass independently and the chosen exact chunk.
                estimates = [a + math.fsum(g * delta) for a, _, g in old]
                top = max(range(16), key=estimates.__getitem__)
                outs = [x[1] for x in old]
                estimates[top], outs[top], _ = chunk_stats(k[groups[top]], v[groups[top]], q)
                nearmass, nearout, _ = chunk_stats(k[-16:], v[-16:], q)
                estimates.append(nearmass)
                outs.append(nearout)
                w = np.exp(np.array(estimates) - max(estimates))
                app = np.sum(w[:,None]*np.array(outs),axis=0)/math.fsum(w)
                span = 2*max(x for j,x in enumerate(r) if j!=top)*math.sqrt(math.fsum(delta**2))/math.sqrt(d)
                bound = min(1., math.tanh(span/4)+math.tanh(span**2/32))
                extra = 16+len(groups[top])
            for arm in ARMS:
                row = parts[arm][i]
                gates[0] &= row["pass"] == i and len(parts[arm]) == 16
                fallback = arm == "guarded" and not refreshed and np.sort(app)[-1]-np.sort(app)[-2] <= 2*bound+1e-9
                expected = ref if arm == "exact" or fallback else stale if arm == "frozen" else app
                approximate = stale if arm == "frozen" else ref if arm == "exact" else app
                visits = len(k) if arm == "exact" else len(k)*refreshed if arm == "frozen" else extra+len(k)*fallback
                summary = 8*(16*(1+4+d+1)+d) if arm in ("routed","guarded") else 0
                if not (np.allclose(row["out"], expected, atol=1e-9, rtol=0)
                        and np.allclose(row["approx"], approximate, atol=1e-9, rtol=0)
                        and row["row_visits"] == visits and row["summary_bytes"] == summary
                        and row["fallback"] == fallback and verify_decision(row, expected)):
                    gates[1] = False
                if arm in ("routed","guarded"):
                    err = float(max(abs(np.array(row["approx"])-ref)))
                    worst = max(worst, err)
                    gates[2] &= abs(row["bound"]-bound)<=1e-9 and err<=bound+1e-9
                correct = verify_decision(row, ref)
                if arm == "guarded":
                    gates[3] &= correct
                change = dict(row, decision=(row["decision"]+1)%4)
                gates[5] &= not verify_decision(change, expected)
                mutants += 1
                for field, value in (("correct", correct), ("fallback", fallback), ("row_visits", visits), ("summary_bytes", summary)):
                    totals[arm][field] += int(value)
                stratum = ":".join(name.split(":")[2:])
                key = (stratum,arm)
                s = strata.setdefault(key, {"correct":0,"fallback":0,"row_visits":0,"total":0})
                s["correct"]+=int(correct); s["fallback"]+=int(fallback); s["row_visits"]+=int(visits); s["total"]+=1
    gates[0] &= set(result["trace"]) == expected_ids and len(expected_ids)*16 == 576
    for arm, vals in totals.items():
        gates[1] &= all(result["metrics"][arm][f] == v for f,v in vals.items())
    return [bool(g) for g in gates], totals, {"/".join(k):v for k,v in strata.items()}, worst, mutants


def main(a,b,out):
    first, second = [json.loads(Path(p).read_text()) for p in (a,b)]
    a,ta,sa,wa,ma = audit(first)
    b,tb,sb,wb,mb = audit(second)
    same = first["trace"] == second["trace"]
    gates = [x and y for x,y in zip(a,b)]
    gates[4] = same
    economies = []
    for result in (first,second):
        m = result["metrics"]
        savings = 1-m["guarded"]["row_visits"]/m["exact"]["row_visits"]
        ratio = m["guarded"]["cpu_per_correct"]/m["exact"]["cpu_per_correct"]
        economies.append({"row_savings":savings,"cpu_ratio":ratio,"gates":[savings>=.5,ratio<=1.]})
    report = {"integrity_gates":gates,"economies":economies,"totals":ta,"strata":sa,
              "max_approx_error":max(wa,wb),"mutants":ma+mb,
              "replays":[{k:v for k,v in r.items() if k!="trace"} for r in (first,second)]}
    Path(out).write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="strata"},indent=2))
    if not all(gates):
        raise SystemExit(1)


if __name__ == "__main__":
    main(*sys.argv[1:])
