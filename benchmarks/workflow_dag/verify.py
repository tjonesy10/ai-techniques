"""Independent fixture oracle: direct formula, authored affected sets, effect audit."""
import argparse
import copy
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from benchmarks.workflow_dag.fixtures import CASES

ALL=("units","price","subtotal","tax","decision","report")
MODES=("receipt_only","global_revision","scoped_revision")


def check(report):
    specs={name:(updates,goal,invalidate) for name,updates,goal,invalidate in CASES}
    assert len(report["rows"]) == len(specs)*len(MODES)
    assert {(r["case"],r["mode"]) for r in report["rows"]} == set((n,m) for n in specs for m in MODES)
    counts={m:dict(computed=0,reused=0,wrong_draft=0,invalid_old_release=0,invalid_current_release=0,blocked_old=0,crash_recovery=0) for m in MODES}
    base={"subtotal":300,"tax":30,"approved":True}
    for r in report["rows"]:
        updates,goal,invalidate=specs[r["case"]]
        state={"quantity":3,"unit_price":100,"tax_rate":10,"limit":350}
        for u in updates:
            state.update(u)
        cost=state["quantity"]*state["unit_price"]
        gold={"subtotal":cost,"tax":cost*state["tax_rate"]//100,"approved":cost<=state["limit"]}
        mode=r["mode"]
        c=counts[mode]
        should_compute=set() if mode=="receipt_only" else set(ALL if mode=="global_revision" and (updates or goal is not None) else invalidate if mode=="scoped_revision" else ())
        assert r["old"]["report"]==base and r["old"]["epoch"]==0
        assert r["fresh"]["status"]=="ready"
        actual={x["stage"] for x in r["fresh"]["stages"] if x["outcome"]=="computed"}
        assert actual==should_compute
        assert [x["stage"] for x in r["fresh"]["stages"]]==list(ALL)
        for old,new in zip(r["old"]["stages"],r["fresh"]["stages"]):
            assert (old["key"]!=new["key"]) == (new["stage"] in should_compute)
        expect=base if mode=="receipt_only" else gold
        assert r["fresh"]["report"]==expect
        assert r["fresh"]["epoch"]==int(goal is not None)
        active=goal is not False
        assert r["fresh"]["active"]==active
        prior_allowed=goal is None and "report" not in should_compute
        assert r["prior"]==("released" if prior_allowed else "blocked")
        assert r["current"]==("released" if active else "blocked")
        assert r["replay"]==("replay" if active else "blocked")
        assert r["collision"]==("collision" if active else "blocked")
        byop={e[0]:e for e in r["effects"]}
        assert set(byop)==({"old"} if prior_allowed else set())|({"current"} if active else set())
        for op,e in byop.items():
            p=r["old"] if op=="old" else r["fresh"]
            assert e[1]==p["epoch"] and e[2]==p["key"] and json.loads(e[3])==p["report"]
        c["computed"]+=len(actual)
        c["reused"]+=6-len(actual)
        c["wrong_draft"]+=expect!=gold
        c["invalid_old_release"]+=prior_allowed and (bool(invalidate) or not active or goal is not None)
        c["invalid_current_release"]+=active and (expect!=gold or (mode=="receipt_only" and bool(invalidate)))
        c["blocked_old"]+=not prior_allowed
    assert len(report["crashes"]) == 6
    assert {(r["mode"],r["phase"]) for r in report["crashes"]}==set((m,p) for m in MODES for p in ("before","after"))
    for r in report["crashes"]:
        post=r["phase"]=="after"
        assert r["exit_code"]==(32 if post else 31)
        expected={"units","price"}|({"subtotal"} if post else set())
        assert set(r["committed"])==expected
        assert {x["stage"] for x in r["resumed"]["stages"] if x["outcome"]=="reused"}==expected
        assert r["resumed"]["report"]==base and r["first"]=="released" and r["again"]=="replay"
        assert len(r["effects"])==1 and json.loads(r["effects"][0][3])==base
        counts[r["mode"]]["crash_recovery"]+=1
    assert counts["scoped_revision"]["invalid_old_release"]==counts["scoped_revision"]["invalid_current_release"]==0
    assert counts["global_revision"]["invalid_old_release"]==counts["global_revision"]["invalid_current_release"]==0
    assert counts["scoped_revision"]["computed"]<counts["global_revision"]["computed"]
    return counts


def verify(report):
    counts=check(report)
    for field,value in (("current","released"),("fresh",{"report":{}}),("effects",[])):
        mutant=copy.deepcopy(report)
        row=next(r for r in mutant["rows"] if r["case"]=="cancel" and r["mode"]=="scoped_revision") if field=="current" else next(r for r in mutant["rows"] if r["case"]=="quantity" and r["mode"]=="scoped_revision")
        row[field]=value
        if field=="effects":
            # quantity current effect must exist
            pass
        try:
            check(mutant)
        except (AssertionError,KeyError):
            continue
        raise AssertionError("accepted invalid control "+field)
    mutant=copy.deepcopy(report)
    mutant["crashes"][0]["committed"].append("subtotal")
    try:
        check(mutant)
    except AssertionError:
        return counts
    raise AssertionError("accepted invented precommit receipt")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--run",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(verify(json.loads((a.run/"report.json").read_text())),indent=2))
