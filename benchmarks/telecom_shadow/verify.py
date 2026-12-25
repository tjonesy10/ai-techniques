"""Independent event replay and explicitly authored per-case oracle."""
import argparse,copy,json
from pathlib import Path
MODES=("fresh","global_cas","scope_cas","scope_receipt","setter","setter_receipt")
# (invalid transitions, raw end on, stale count, receipt replay count, hold)
DEFAULT=(0,True,0,0,False)
EXCEPTIONS={
 ("between_on","fresh"):(1,True,0,0,False),
 ("between_on","global_cas"):(0,True,1,0,False),
 ("between_on","scope_cas"):(0,True,1,0,False),
 ("between_on","scope_receipt"):(0,True,1,0,False),
 ("unrelated","global_cas"):(0,True,1,0,False),
 ("aba","global_cas"):(0,True,1,0,False),
 ("aba","scope_cas"):(0,True,1,0,False),
 ("aba","scope_receipt"):(0,True,1,0,False),
 ("lost_after","scope_receipt"):(0,True,0,1,False),
 ("lost_after","setter_receipt"):(0,True,0,1,False),
 ("lost_before_user_on","scope_receipt"):(0,True,1,0,True),
 ("lost_after_override","fresh"):(1,True,0,0,False),
 ("lost_after_override","global_cas"):(1,True,0,0,False),
 ("lost_after_override","scope_cas"):(1,True,0,0,False),
 ("lost_after_override","setter"):(1,True,0,0,False),
 ("lost_after_override","scope_receipt"):(0,False,0,1,False),
 ("lost_after_override","setter_receipt"):(0,False,0,1,False),
}
SCENARIOS=("clean","pre_on","between_on","unrelated","aba","lost_after","lost_before","lost_before_user_on","lost_after_override")
def check(row):
    on=False;rev=world=invalid=stale=replay=0;override=False;receipts={};last_read=None;last_dispatch=None
    for e in row["events"]:
        kind=e["kind"]
        if kind=="read":
            if e["on"]!=on:raise ValueError("read mismatch")
            last_read=[on,rev,world]
        elif kind=="user":
            if e["before"]!=on:raise ValueError("user previous")
            if e["after"]!=on:rev+=1;world+=1
            on=e["after"];override=e["override"]
        elif kind=="unrelated":world+=1
        elif kind=="dispatch":
            if e["before"]!=on or e["mode"]!=row["mode"]:raise ValueError("dispatch previous")
            mode=e["mode"];k=e["key"];s=e["snapshot"];result=e["result"]
            if s!=last_read:raise ValueError("unread snapshot")
            if result=="lost_before":pass
            elif k in receipts:
                if (s,"replay_"+receipts[k][1])!=(receipts[k][0],result):raise ValueError("false replay")
                replay+=1
            elif result=="stale":
                if not (mode=="global_cas" and s[2]!=world or mode in ("scope_cas","scope_receipt") and s[1]!=rev):raise ValueError("false stale")
                stale+=1
            else:
                if (mode=="global_cas" and s[2]!=world or mode in ("scope_cas","scope_receipt") and s[1]!=rev):raise ValueError("allowed stale")
                after=True if mode.startswith("setter") else not on
                if result!=("applied" if on!=after else "noop"):raise ValueError("effect result")
                if on!=after:
                    invalid+=override or not after;rev+=1;world+=1
                on=after
                if mode.endswith("receipt"):receipts[k]=(s,result)
            if on!=e["after"]:raise ValueError("effect state")
            last_dispatch=e
        elif kind=="lost_ack":
            if not last_dispatch or last_dispatch["key"]!=e["key"] or last_dispatch["result"]!="applied":raise ValueError("ack target")
            continue
        else:raise ValueError("event")
        if e["rev"]!=rev or e["world"]!=world:raise ValueError("revision mismatch")
    if (row["invalid"],row["on"],row["appropriate"])!=(invalid,on,on!=override):raise ValueError("row summary")
    actual=(invalid,on,stale,replay,row["status"]=="ambiguous_hold")
    if actual!=EXCEPTIONS.get((row["scenario"],row["mode"]),DEFAULT):raise ValueError("oracle: "+str((row["scenario"],row["mode"],actual)))
def verify(run):
    rows=[json.loads(l) for l in (run/"rows.jsonl").read_text().splitlines()]
    if {(r["scenario"],r["mode"]) for r in rows}!={(s,m) for s in SCENARIOS for m in MODES} or len(rows)!=54:raise ValueError("coverage")
    for r in rows:check(r)
    x=next(r for r in rows if r["scenario"]=="lost_after" and r["mode"]=="scope_receipt")
    bad=copy.deepcopy(x);next(e for e in bad["events"] if e["kind"]=="dispatch")["before"]=True
    replay=copy.deepcopy(x);next(e for e in replay["events"] if e.get("result","").startswith("replay_"))["key"]="phantom"
    missing=copy.deepcopy(x);missing["events"].pop(0)
    for r in (bad,replay,{**x,"on":False},missing):
        try:check(r)
        except ValueError:pass
        else:raise AssertionError("accepted negative")
    report=json.loads((run/"report.json").read_text())
    for mode in MODES:
        rr=[r for r in rows if r["mode"]==mode];events=[e for r in rr for e in r["events"]]
        rec={"n":len(rr),"raw_end_on":sum(r["on"] for r in rr),"appropriate_end":sum(r["appropriate"] for r in rr),"invalid_transitions":sum(r["invalid"] for r in rr),"invalid_cases":sum(r["invalid"]>0 for r in rr),"reads":sum(e["kind"]=="read" for e in events),"dispatches":sum(e["kind"]=="dispatch" for e in events),"stale":sum(e.get("result")=="stale" for e in events),"replay":sum(e.get("result","").startswith("replay_") for e in events),"holds":sum(r["status"]=="ambiguous_hold" for r in rr),"unrelated_stale":sum(e.get("result")=="stale" for r in rr if r["scenario"]=="unrelated" for e in r["events"]),"state_changing_dispatches":sum(e["kind"]=="dispatch" and e["before"]!=e["after"] for e in events)}
        if rec!=report["metrics"][mode]:raise ValueError("report mismatch")
    print("Verified 54 scripted outcomes, every event/state revision, plus four negative controls.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--run",type=Path,required=True);a=p.parse_args();verify(a.run)
