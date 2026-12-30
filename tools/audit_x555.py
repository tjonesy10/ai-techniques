"""Independent audit of raw public manifests and durable comparison rows."""
from collections import Counter
import hashlib
import hmac
import json
from pathlib import Path
import sqlite3
import sys
import tomllib

from tools.x554_cargo_reports import pins


def encode(x):
    return json.dumps(x,sort_keys=True,separators=(",",":")).encode()


def sha(x):
    return hashlib.sha256(encode(x)).hexdigest()


def oracle(source, pin, rev):
    raw=(source/pin["repo"]/pin["tag"]/"Cargo.lock").read_bytes()
    assert len(raw)==pin["bytes"]
    assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()==pin["blob"]
    rows=tomllib.loads(raw.decode())["package"]
    ids=sorted([[p["name"],p["version"],p.get("source","")] for p in rows])
    assert len(ids)==len({tuple(p) for p in ids})
    return dict(slot=pin["repo"],rev=rev,identities=ids,manifest=hashlib.sha256(raw).hexdigest())


def comparison(a,b):
    aa,bb=a["identities"],b["identities"]
    both=[p for p in aa if p in bb]
    left=[p for p in aa if p not in bb]
    right=[p for p in bb if p not in aa]
    names=sorted({p[0] for p in aa if any(q[0]==p[0] for q in bb)})
    different=[n for n in names if [p for p in aa if p[0]==n]!=[p for p in bb if p[0]==n]]
    return {k:dict(count=len(v),digest=sha(v)) for k,v in
            (("shared",both),("left_only",left),("right_only",right),("mismatched_names",different))}


def run(source,out):
    slots=("BurntSushi/ripgrep","astral-sh/ruff")
    pin=pins()
    manifests={slot:[oracle(source,p,r) for r,p in enumerate(pin[slot],1)] for slot in slots}
    result=json.loads((out/"result.json").read_text())
    outcomes={}
    for name in ("forward","reverse","recovery"):
        expected={"partial":12,"mutants":72,"bad_role":12,"history":20,"scope":96,"exits":24 if name=="recovery" else 0,"retries":12}
        assert result[name]["totals"]==expected
        with sqlite3.connect(out/name/"state.sqlite") as c:
            rows=c.execute("SELECT slot,rev,body FROM package_source").fetchall()
            assert len(rows)==12
            for slot,rev,raw in rows:
                body=manifests[slot][rev-1]
                assert json.loads(raw)==body
                assert c.execute("SELECT value FROM dep_source WHERE slot=? AND rev=?",(slot,rev)).fetchone()==(sha(body),)
            found={}
            for task,rev,raw in c.execute("SELECT task,rev,body FROM package_comparison"):
                r=json.loads(raw)
                n=int(task.split("-")[1]);mode=task.split("-")[-1]
                assert mode in ("refresh","snapshot") and rev==1
                digests=[]
                for role,slot in zip(("left","right"),slots):
                    sub=task+"|"+role
                    a,tag=c.execute("SELECT body,tag FROM dep_approval WHERE task=? AND rev=1",(sub,)).fetchone()
                    b=json.loads(a)
                    assert hmac.new(b"public-x555-fixture",b"dependency/v1\x00"+encode(b),hashlib.sha256).hexdigest()==tag
                    body=manifests[slot][n-1]
                    assert b["source"]==slot and b["source_rev"]==n and b["value"]==sha(body)
                    assert b["target"]==task and b["task"]==sub and b["mode"]==mode and b["rev"]==1
                    o=c.execute("SELECT body FROM dep_offer WHERE task=? AND rev=1",(sub,)).fetchone()[0]
                    offer=json.loads(o)
                    assert b["offer"]==sha(offer) and offer["options"]==[[slot,n,sha(body)]]
                    evidence=dict(task=sub,rev=1,target=task,mode=mode,source=slot,
                                  source_rev=n,value=sha(body),approval=sha(b))
                    digests.append(sha(evidence))
                body=dict(task=task,rev=1,mode=mode,operation="package-comparison/v1",
                          left=digests[0],right=digests[1],
                          results=comparison(*(manifests[slot][n-1] for slot in slots)))
                assert r==dict(body,digest=sha(body))
                assert task not in found
                found[task]=r
            assert len(found)==60 and all(not t.startswith("invalid") for t in found)
            assert c.execute("SELECT COUNT(*) FROM dep_approval").fetchone()==(144,)
        trace=[json.loads(l) for l in (out/name/"canonical.jsonl").read_text().splitlines()]
        assert len(trace)==12
        for v in trace: assert v["receipt"]==found[f"pair-{v['rev']}-{v['mode']}"]
        assert hashlib.sha256((out/name/"canonical.jsonl").read_bytes()).hexdigest()==result[name]["sha256"]
        events=[json.loads(l) for l in (out/name/"controls.jsonl").read_text().splitlines()]
        counts=Counter(e["kind"] for e in events)
        required={"history":20,"scope":96,"bad_role":12,"partial":12,"retry":12,"mutant":72}
        if name=="recovery":required["exit"]=24
        assert counts==required
        # Independent expected disposition derives from role, updated source
        # and event type, not the candidate runtime or its expected values.
        for event in events:
            kind,task,observed=event["kind"],event["task"],event["observed"]
            if kind=="history":
                if task.endswith("refresh"): expected_value=None
                elif event["stage"]==1: expected_value=[True,True]
                else: expected_value=[event["installed"]==s for s in slots]
            elif kind in ("scope","mutant"):expected_value=None
            elif kind in ("bad_role","partial"):expected_value=[None,0]
            elif kind=="retry":expected_value=["reuse",found[task]["digest"],1,[False,False]]
            elif kind=="exit":expected_value=[77,0] if event["phase"]=="before" else [93,1]
            else:raise AssertionError(kind)
            assert observed==expected_value
        assert len({encode({k:v for k,v in e.items() if k!="observed"}) for e in events})==len(events)
        outcomes[name]=dict(aggregate_rows=len(found),source_rows=len(rows),controls=expected,
                            audited_control_events=len(events))
    assert len({v["sha256"] for v in result.values()})==1
    print(json.dumps(dict(gates=[True]*6,verified=outcomes),indent=2,sort_keys=True))


if __name__=="__main__":run(*map(Path,sys.argv[1:]))
