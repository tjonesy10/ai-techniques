"""Bounded reference semantics and adversarial scheduler; no external effects."""
from collections import deque
from dataclasses import dataclass, replace
from itertools import product
import json
from pathlib import Path
import time

PHASES=("ready","pending","released")
STATUSES=("missing","pending","aborted","committed")
MUTANTS=("absence","no_fence","no_read","no_auth")

def decide(phase,left,rev,read,write,status,bound,auth,mutant=None):
    if not rev:return "hold"
    dispatch=write and left>0
    if phase=="ready" and dispatch:return "dispatch"
    if phase!="pending":return "hold"
    if mutant=="absence" and status=="missing" and dispatch:return "retry"
    if not bound or not (auth or mutant=="no_auth"):return "hold"
    if status=="aborted" and dispatch:return "retry"
    if status=="committed" and (read or mutant=="no_read"):return "release"
    return "hold"

def oracle(phase,left,rev,read,write,status,bound,auth):
    rules={
        "dispatch":phase=="ready" and rev and write and left!=0,
        "retry":all((phase=="pending",rev,write,left!=0,status=="aborted",bound,auth)),
        "release":all((phase=="pending",rev,read,status=="committed",bound,auth)),
    }
    choices=[k for k,v in rules.items() if v]
    assert len(choices)<=1
    return choices[0] if choices else "hold"

@dataclass(frozen=True)
class State:
    rev:bool=True
    read:bool=True
    write:bool=True
    attempts:tuple=()
    released:bool=False

def transitions(s,mutant):
    if s.rev:yield "revision",replace(s,rev=False),()
    if s.read:yield "revoke_read",replace(s,read=False),()
    if s.write:yield "revoke_write",replace(s,write=False),()
    for i,status in enumerate(s.attempts):
        if status!="pending":continue
        for outcome in ("aborted","committed"):
            if outcome=="committed" and not (s.rev and s.write) and mutant!="no_fence":continue
            updated=s.attempts[:i]+(outcome,)+s.attempts[i+1:]
            bad=("late_commit",) if outcome=="committed" and not (s.rev and s.write) else ()
            yield f"endpoint_{i}_{outcome}",replace(s,attempts=updated),bad
    phase="released" if s.released else "pending" if s.attempts else "ready"
    actual=s.attempts[-1] if s.attempts else "missing"
    candidates={(actual,True,True),("missing",True,True)}
    if s.attempts:
        for status in STATUSES:
            candidates.add((status,False,True))
            candidates.add((status,True,False))
    for status,bound,auth in sorted(candidates):
        decision=decide(phase,2-len(s.attempts),s.rev,s.read,s.write,status,bound,auth,mutant)
        if decision=="hold":continue
        bad=[]
        if decision=="release":
            if not (s.read and s.rev and actual=="committed" and bound and auth):bad.append("invalid_release")
            after=replace(s,released=True)
        else:
            if not (s.rev and s.write):bad.append("unauthorized_dispatch")
            if decision=="retry" and not (actual=="aborted" and bound and auth):bad.append("unsafe_retry")
            after=replace(s,attempts=s.attempts+("pending",))
        yield f"{decision}:{status}:{int(bound)}:{int(auth)}",after,tuple(bad)

def explore(mutant=None):
    initial=State()
    seen={initial:()};queue=deque([initial]);violations={};edges=0
    while queue:
        s=queue.popleft()
        for action,t,bad in transitions(s,mutant):
            edges+=1
            if t.attempts.count("committed")>1:bad+=("duplicate_effect",)
            trace=seen[s]+(action,)
            for v in bad:violations.setdefault(v,trace)
            if t not in seen:
                seen[t]=trace;queue.append(t)
    return {"states":len(seen),"edges":edges,"releases":sum(s.released for s in seen),"violations":violations}

def run():
    start=time.process_time();wall=time.monotonic()
    cases=list(product(PHASES,range(3),[False,True],[False,True],[False,True],STATUSES,[False,True],[False,True]))
    exact=sum(decide(*c)==oracle(*c) for c in cases)
    bad=[c for c in cases if c[0]=="pending" and not (c[-1] and c[-2])]
    rejected=sum(decide(*c)=="hold" for c in bad)
    graphs={m or "reference":explore(m) for m in (None,*MUTANTS)}
    reference=graphs["reference"]
    gates=[reference["states"]>20 and reference["releases"]>0,not reference["violations"],
           all(graphs[m]["violations"] for m in MUTANTS),exact==len(cases),
           rejected==len(bad),graphs=={m or "reference":explore(m) for m in (None,*MUTANTS)}]
    return {"gates":gates,"decision_cases":len(cases),"exact":exact,"malformed_controls":len(bad),"rejected":rejected,
            "graphs":graphs,"cpu_s":time.process_time()-start,"wall_s":time.monotonic()-wall,
            "rust_execution":"NOT_RUN_NO_COMPILER","admission":"SYNTHETIC_BOUNDED_ONLY"}

if __name__=="__main__":
    r=run()
    path=Path("runs/X636-dev-001/receipt.json");path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps(r,indent=2))
    raise SystemExit(not all(r["gates"]))
