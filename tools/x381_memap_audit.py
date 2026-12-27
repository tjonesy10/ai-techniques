"""Independent declarative reconstruction and outcome audit; no scorer imports."""
import copy,json,sys,time,resource
from collections import defaultdict
from fractions import Fraction
from pathlib import Path
ARMS=("no_memory","scoped_rank","page_veto","exact_veto","defeasible","check_all")

def expected(c,arm):
    eligible=set(c["allowed"])
    records=defaultdict(list)
    for r in c["history"]:
        if r["page"]==c["page"] and (arm=="page_veto" or (r["task"]==c["task"] and r["state"]==c["state"])):
            records[r["action"]].append(r)
    scores={a:Fraction(0) for a in eligible}
    denied=set()
    for a in eligible:
        rs=records[a]
        if arm in ("page_veto","exact_veto"):
            if False in {r["ok"] for r in rs}: denied.add(a)
            elif rs: scores[a]=Fraction(sum(r["ret"] for r in rs),len(rs))
        elif arm in ("scoped_rank","defeasible"):
            prior=[r for r in rs if r["verified"]]
            current=[r for r in prior if r["rev"]==c["rev"]]
            if current:
                latest=current[-1]
                if arm=="defeasible" and not latest["ok"]: denied.add(a)
                scores[a]=Fraction(latest["ret"])
            elif prior: scores[a]=Fraction(sum(r["ret"] for r in prior),len(prior))
    order=sorted(eligible-denied,key=lambda a:(-scores[a],a))
    considered=order if arm=="check_all" else order[:2]
    hits=[i for i,a in enumerate(considered) if a in c["feasible"]]
    first=hits[0] if hits else None
    checked=considered if arm=="check_all" or first is None else considered[:first+1]
    return dict(id=c["id"],arm=arm,order=order,veto=sorted(denied),
                checks=[[a,a in c["feasible"]] for a in checked],accepted=considered[first] if first is not None else None)

def audit(fixture,rows):
    cases={c["id"]:c for c in fixture["cases"]}
    seen=set(); counts=defaultdict(lambda:defaultdict(int))
    for row in rows:
        key=(row["id"],row["arm"])
        if key in seen or row["id"] not in cases or row["arm"] not in ARMS: raise ValueError("bad membership")
        seen.add(key); c=cases[row["id"]]
        if row!=expected(c,row["arm"]): raise ValueError("incorrect trace")
        for label in ("all", c["stratum"]):
            d=counts[(str(c["seed"]),label,row["arm"])]
            d["n"]+=1; d["accepted"]+=row["accepted"] is not None
            d["checks"]+=len(row["checks"])
            d["invalid"]+=row["accepted"] is not None and row["accepted"] not in set(c["allowed"])&set(c["feasible"])
            d["false_veto"]+=len(set(row["veto"])&set(c["allowed"])&set(c["feasible"]))
    if len(seen)!=len(cases)*len(ARMS): raise ValueError("incomplete")
    return counts

def main():
    start=time.process_time()
    fixture=json.loads(Path(sys.argv[1]).read_text())
    raw=json.loads(Path(sys.argv[2]).read_text())
    counts=audit(fixture,raw["rows"])
    corrupt=copy.deepcopy(raw["rows"])
    corrupt[0]["accepted"]=99
    rejected=False
    try: audit(fixture,corrupt)
    except ValueError: rejected=True
    report={}
    gates={}
    for seed in map(str,fixture["seeds"]):
        report[seed]={s:{a:dict(counts[seed,s,a]) for a in ARMS} for s in ["all",*fixture["strata"]]}
        d=report[seed]["all"]; x=d["defeasible"]
        gates[seed]=dict(zero_false_veto=x["false_veto"]==0,controls=d["page_veto"]["false_veto"]>0 and d["exact_veto"]["false_veto"]>0,
                          quality=x["accepted"]>=max(d["scoped_rank"]["accepted"],d["exact_veto"]["accepted"]),
                          budget=all(len(r["checks"])<=2 for r in raw["rows"] if r["arm"]!="check_all"),
                          valid=all(v["invalid"]==0 for v in d.values()),
                          reference_gap=(d["check_all"]["accepted"]-x["accepted"])*20<=x["n"])
    out=dict(rows=len(raw["rows"]),counts=report,gates=gates,corrupt_rejected=rejected,
             gates_pass=rejected and all(all(v.values()) for v in gates.values()),
             score_cpu_seconds=raw["cpu_seconds"],score_rss_kib=raw["max_rss_kib"],
             audit_cpu_seconds=time.process_time()-start,audit_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    Path(sys.argv[3]).write_text(json.dumps(out,indent=2)+"\n")
    print(json.dumps({"gates":gates,"gates_pass":out["gates_pass"],"aggregate":{s:report[s]["all"] for s in report}}))
if __name__=="__main__": main()
