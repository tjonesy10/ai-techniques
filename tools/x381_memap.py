"""Synthetic executable memory comparison. No real tool actions."""
import json, sys, time, resource
from pathlib import Path
ARMS=("no_memory","scoped_rank","page_veto","exact_veto","defeasible","check_all")

def candidate_order(context,arm):
    """No feasibility labels are passed into the proposer."""
    scored=[]
    veto=[]
    for a in context["allowed"]:
        history=[r for r in context["history"] if r["action"]==a and r["page"]==context["page"]]
        if arm!="page_veto":
            history=[r for r in history if (r["task"],r["state"])==(context["task"],context["state"])]
        if arm in ("no_memory","check_all"):
            score=0
        elif arm in ("scoped_rank","defeasible"):
            verified=[r for r in history if r["verified"]]
            current=[r for r in verified if r["rev"]==context["rev"]]
            if arm=="defeasible" and current and not current[-1]["ok"]:
                veto.append(a); continue
            score=current[-1]["ret"] if current else (sum(r["ret"] for r in verified)/len(verified) if verified else 0)
        else:
            if any(not r["ok"] for r in history):
                veto.append(a); continue
            score=sum(r["ret"] for r in history)/len(history) if history else 0
        scored.append((-score,a))
    return [a for _,a in sorted(scored)],veto

def evaluate(case,arm):
    context={k:v for k,v in case.items() if k!="feasible"}
    order,veto=candidate_order(context,arm)
    checks=[]; accepted=None
    for a in order[:len(case["allowed"]) if arm=="check_all" else 2]:
        ok=a in case["allowed"] and a in case["feasible"]
        checks.append([a,ok])
        if ok and accepted is None: accepted=a
        if ok and arm!="check_all": break
    return dict(id=case["id"],arm=arm,order=order,veto=veto,checks=checks,accepted=accepted)

def main():
    start=time.process_time()
    cases=json.loads(Path(sys.argv[1]).read_text())["cases"]
    rows=[evaluate(c,a) for c in cases for a in ARMS]
    Path(sys.argv[2]).write_text(json.dumps(dict(rows=rows,cpu_seconds=time.process_time()-start,
                                                max_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),separators=(",",":"))+"\n")
if __name__=="__main__": main()
