"""Retrospective integration: hash-only X551 labels, simulated confirmation."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import resource
import sys
import time
from collections import Counter

from runtime import cross_service_dependency as d
from runtime.persistent_worker import hash_of

PIN = "e9da54f539e336d0fa8511b9e290c60305fb9036b424d2a32d5216e354806fe6"
KEY = b"public-X552-fixture-key-not-real-authority"


def load(path):
    b = Path(path).read_bytes()
    if hashlib.sha256(b).hexdigest()!=PIN:
        raise ValueError("X551 source pin")
    return [json.loads(line) for line in b.splitlines()]


def case_id(row):
    return hash_of([row[k] for k in ("dialogue","turn","frame","annotation")])


def abrupt(path,task,phase):
    pid=os.fork()
    if pid==0:
        try:
            d.publish(path,task,KEY,phase)
        finally:
            os._exit(1)
    _,status=os.waitpid(pid,0)
    return os.waitstatus_to_exitcode(status)


def scenario(path,row,mode,crash):
    case=case_id(row)
    task=case+":"+mode
    ref=row["reference"]
    out=dict(case=case,mode=mode,target=row["target"])
    if ref["kind"]=="literal":
        out["literal"]=d.publish(path,task,KEY)[0]
        return out
    option=next(o for o in row["options"] if o["slot"]==ref["source"])
    value=min(set(option["values"]) & set(ref["values"]))
    source=task+":"+option["slot"]
    rev=option["turn"]+1
    alt=hash_of(["next",value])
    # Single selected source card and exact digest represent explicit fixture
    # confirmation, not a natural-language guess or live human decision.
    d.install(path,source,rev,value)
    sibling=task+":decoy"
    d.install(path,sibling,rev,value)
    offer=d.offer(path,task,1,row["target"],mode,[[source,rev,value]])
    b=dict(task=task,rev=1,target=row["target"],mode=mode,source=source,
           source_rev=rev,value=value,source_epoch=1,target_epoch=1,offer=offer)
    out.update(source=option["slot"],source_rev=rev,value=value,initial_hold=d.publish(path,task,KEY)[0])
    out["forged_scope"]=d.approve(path,dict(b,target="other-target"),d.sign(dict(b,target="other-target"),KEY),KEY)
    wrong=dict(b,source=sibling)
    out["forged_source"]=d.approve(path,wrong,d.sign(wrong,KEY),KEY)
    out["altered_signature"]=d.approve(path,b,"0"*64,KEY)
    out["approve"]=d.approve(path,b,d.sign(b,KEY),KEY)
    if crash:
        out["exit_before"]=abrupt(path,task,"before")
        out["exit_after"]=abrupt(path,task,"after")
    status,r,h=d.publish(path,task,KEY)
    out["initial"]=[status,h,r["source"],r["value"]]
    out["repeat"]=d.publish(path,task,KEY)[0]
    out["mutation"]=d.read(path,task,dict(r,source=sibling),KEY) is None
    out["natural_collisions"]=0
    out["natural_held"]=0
    for o in row["options"]:
        if o["slot"]!=option["slot"] and set(o["values"]) & set(ref["values"]):
            out["natural_collisions"]+=1
            # natural same-value alternatives never substitute for selected slot.
            decoy=task+":"+o["slot"]
            d.install(path,decoy,o["turn"]+1,value)
            out["natural_held"]+=d.read(path,task,dict(r,source=decoy,source_rev=o["turn"]+1),KEY) is None
    # Same-value revision, then changed value. Snapshot reads only historical.
    d.install(path,source,rev+1,value)
    out["same_revision"]=[d.publish(path,task,KEY)[0], (d.read(path,task,r,KEY) or {}).get("historical")]
    d.install(path,source,rev+2,alt)
    out["changed_revision"]=[d.publish(path,task,KEY)[0],(d.read(path,task,r,KEY) or {}).get("historical")]
    d.grant(path,"source:"+source,False)
    out["source_revoked"]=d.publish(path,task,KEY)[0]
    d.grant(path,"source:"+source,True)
    out["source_restored"]=d.publish(path,task,KEY)[0]
    # Reconfirm source after restoring its grant so target revocation is
    # independently tested rather than masked by an already stale source epoch.
    interim_offer=d.offer(path,task,2,row["target"],mode,[[source,rev+2,alt]])
    interim=dict(b,rev=2,source_rev=rev+2,value=alt,source_epoch=3,offer=interim_offer)
    out["interim_approve"]=d.approve(path,interim,d.sign(interim,KEY),KEY)
    with d.transaction(path) as c:
        out["before_target_revoke_eligible"]=d.eligible(c,task,KEY) is not None
    d.grant(path,"target:"+task,False)
    out["target_revoked"]=d.publish(path,task,KEY)[0]
    d.grant(path,"target:"+task,True)
    out["target_restored"]=d.publish(path,task,KEY)[0]
    out["old_approval"]=d.approve(path,b,d.sign(b,KEY),KEY)
    new_offer=d.offer(path,task,3,row["target"],mode,[[source,rev+2,alt]])
    new=dict(b,rev=3,source_rev=rev+2,value=alt,source_epoch=3,target_epoch=3,offer=new_offer)
    out["before_renewal"]=d.publish(path,task,KEY)[0]
    out["renewal"]=d.approve(path,new,d.sign(new,KEY),KEY)
    stat,r2,h2=d.publish(path,task,KEY)
    out["renewed"]=[stat,h2,r2["source"],r2["value"]]
    out["old_receipt_held"]=d.read(path,task,r,KEY) is None
    out["new_receipt_exact"]=d.read(path,task,r2,KEY)==dict(historical=False,receipt=r2)
    # Materialize the deliberately inadequate rule. These are matching digests
    # presented with wrong identity or stale revision, not authorized actions.
    candidates=[value,value] + [value for o in row["options"]
                    if o["slot"]!=option["slot"] and value in o["values"]]
    out["unsafe_value_only_wrong_accepts"]=sum(x==value for x in candidates)
    return out


def run(rows,out,reverse):
    path=out/("reverse.sqlite" if reverse else "forward.sqlite")
    path.unlink(missing_ok=True)
    crash_ids=set(sorted(case_id(r) for r in rows if r["reference"]["kind"]=="copy")[:12])
    start=time.perf_counter(); cpu=time.process_time(); child=resource.getrusage(resource.RUSAGE_CHILDREN)
    traces=[]
    for r in reversed(rows) if reverse else rows:
        for mode in ("snapshot","refresh"):
            traces.append(scenario(path,r,mode,mode=="refresh" and case_id(r) in crash_ids))
    traces.sort(key=lambda x:(x["case"],x["mode"]))
    with sqlite3.connect(path) as c:
        count=c.execute("SELECT COUNT(*) FROM dep_report").fetchone()[0]
    child_end=resource.getrusage(resource.RUSAGE_CHILDREN)
    child_cpu=child_end.ru_utime+child_end.ru_stime-child.ru_utime-child.ru_stime
    timing=dict(cpu_s=time.process_time()-cpu+child_cpu,child_cpu_s=child_cpu,wall_s=time.perf_counter()-start,
                sqlite_bytes=path.stat().st_size,report_count=count,
                trace_sha256=hash_of(traces))
    (out/("reverse.jsonl" if reverse else "forward.jsonl")).write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in traces))
    path.unlink()
    return timing


if __name__=="__main__":
    rows=load(sys.argv[1]); out=Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
    f=run(rows,out,False); rev=run(rows,out,True)
    (out/"result.json").write_text(json.dumps(dict(forward=f,reverse=rev),indent=2)+"\n")
