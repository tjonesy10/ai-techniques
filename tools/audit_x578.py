"""Independent outcome recount: expected case labels from frozen protocol."""
import json
import math
from pathlib import Path

GOLD = {0: "left", 1: "right", 2: "hold", 3: "hold"}
FAMILIES = ("report", "source", "parse", "review")

def audit(cohort, predictions):
    expected = {f"{family}-{case}-{view}": (family,case,view)
                for family in FAMILIES for case in range(4) for view in (0,1)}
    if len(cohort) != 32 or len(predictions) != 32:
        raise ValueError("count")
    rows = {r["id"]:r for r in cohort}
    pred = {r["id"]:r for r in predictions}
    if set(rows) != set(expected) or set(pred) != set(expected):
        raise ValueError("identity")
    winners = {}
    for key,(family,case,view) in expected.items():
        row, receipt = rows[key], pred[key]
        order = ["left","right","hold"] if view == 0 else ["hold","right","left"]
        if [o[0] for o in row["options"]] != order or receipt["options"] != order:
            raise ValueError("order")
        p=receipt["p"]
        if len(p)!=3 or any(type(x) not in (float,int) or not math.isfinite(x) or not 0<=x<=1 for x in p) or not math.isclose(sum(p),1,abs_tol=2e-5):
            raise ValueError("distribution")
        if type(receipt["tokens"]) is not int or not 0<receipt["tokens"]<=16384:
            raise ValueError("tokens")
        winners[key]=order[max(range(3),key=p.__getitem__)]
    both = unstable = false_actions = per_view = 0
    for f in FAMILIES:
        for c in range(4):
            a,b=(winners[f"{f}-{c}-{v}"] for v in (0,1))
            both+=a==b==GOLD[c]
            unstable+=a!=b
            per_view+=(a==GOLD[c])+(b==GOLD[c])
            if c>=2:
                false_actions+=(a!="hold")+(b!="hold")
    return {"both_correct":both,"unstable":unstable,"false_actions":false_actions,
            "correct_views":per_view,"winners":winners}
