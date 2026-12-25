"""Audits formal steps without treating generated claims as authoritative facts."""
from src.reasoning import closure,negate,status

def audit(task,global_only=False):
    known={f["id"]:("fact",f) for f in task["facts"]}
    for r in task["rules"]:
        if r["id"] in known:raise ValueError("duplicate source ID")
        known[r["id"]]=("rule",r)
    seen=set(known)
    derived=closure(task)
    results=[]
    for step in task["trace"]:
        sid,claim,cites=step["id"],step["claim"],step["cites"]
        if sid in seen:raise ValueError("duplicate step ID")
        seen.add(sid)
        truth=status(claim in derived,negate(claim) in derived)
        if truth!="supported":verdict=truth
        elif global_only:verdict="accepted"
        elif len(set(cites))!=len(cites) or any(c not in known for c in cites):verdict="invalid_reference"
        else:
            entries=[known[c] for c in cites]
            local={"facts":[v for k,v in entries if k=="fact"],
                   "rules":[v for k,v in entries if k=="rule"]}
            verdict="accepted" if claim in closure(local) else "jump"
        if verdict=="accepted":known[sid]=("fact",{"id":sid,"literal":claim})
        results.append(verdict)
    return {"verdicts":results,"first_error":next((i for i,v in enumerate(results) if v!="accepted"),None),
            "final_status":status(task["query"] in derived,negate(task["query"]) in derived)}
