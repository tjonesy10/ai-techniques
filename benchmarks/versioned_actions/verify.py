"""Check independently authored expected table and actual SQLite transition order."""
import argparse,copy,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from benchmarks.versioned_actions.fixtures import GOLD,MODES

def check(row):
    name,mode=row["name"],row["mode"]
    expected=GOLD[name][MODES.index(mode)]
    applied=expected in ("applied","already_applied")
    if row["outcome"]!=expected or row["receipts"]!=([["one","A"]] if applied else []):raise ValueError("outcome/receipt")
    if row["retry"]!=("already_applied" if applied else expected):raise ValueError("retry")
    if row["collision"]!="collision" or not row["registration_same"] or not row["registration_collision"]:raise ValueError("binding")
    if row["crash"]!=(91 if name=="lost_ack" else None):raise ValueError("crash")
    log=row["transitions"]
    if sum(t[0]=="effect" for t in log)!=int(applied):raise ValueError("duplicate effect")
    if mode=="epoch_trace" and any(t[0]=="effect" and t[1]!=1 for t in log):raise ValueError("stale epoch")

def race(row):
    log=row["transitions"];mode=row["mode"]
    if not row["rotation"] or log.count(["policy",2,None])!=1:raise ValueError("rotation")
    if row["outcome"]=="applied":
        if row["receipts"]!=[["one","A"]] or len(log)!=2:raise ValueError("effect")
        before=log[0][0]=="effect";epoch=1 if before else 2
        if ["effect",epoch,"one"] not in log or (mode=="epoch_trace" and not before):raise ValueError("race stale")
    elif row["outcome"]=="stale_epoch":
        if mode!="epoch_trace" or log!=[["policy",2,None]] or row["receipts"]:raise ValueError("stale result")
    else:raise ValueError("unexpected race outcome")

def verify(run):
    rows=[json.loads(line) for p in sorted(run.glob("cases-*.jsonl")) for line in p.read_text().splitlines()]
    races=json.loads((run/"races.json").read_text());report=json.loads((run/"report.json").read_text())
    assert len(rows)==384 and len({(r["seed"],r["name"],r["mode"]) for r in rows})==384
    assert len(races)==18 and len({(r["i"],r["mode"]) for r in races})==18
    for r in rows:check(r)
    for r in races:race(r)
    for mode in MODES:
        m=[r for r in rows if r["mode"]==mode];rr=[r for r in races if r["mode"]==mode]
        truth={"n":128,"effect_count":sum(bool(r["receipts"]) for r in m),"contract_violations":sum(bool(r["receipts"]) and GOLD[r["name"]][2] not in ("applied","already_applied") for r in m),"crash_exits":sum(r["crash"]==91 for r in m),"collision_rejections":sum(r["collision"]=="collision" and r["registration_collision"] for r in m),"races":6,"race_old_epoch_effects_after_rotation":sum(["effect",2,"one"] in r["transitions"] for r in rr)}
        if truth!=report["metrics"][mode]:raise ValueError("summary")
    good=next(r for r in rows if r["name"]=="fresh" and r["mode"]=="epoch_trace")
    bad=next(r for r in rows if r["name"]=="epoch_only" and r["mode"]=="epoch_trace")
    controls=[(check,{**good,"receipts":[]}), (check,{**bad,"outcome":"applied","receipts":[["one","A"]]}),(check,{**good,"collision":"already_applied"}),(race,{"mode":"epoch_trace","rotation":True,"outcome":"applied","receipts":[["one","A"]],"transitions":[["policy",2,None],["effect",2,"one"]]})]
    for fn,r in controls:
        try:fn(r)
        except ValueError:pass
        else:raise AssertionError("negative accepted")
    print("Verified 384 paired outcomes, 18 transaction races, aggregates, four negative controls.")
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--run",type=Path,required=True);a=p.parse_args();verify(a.run)
