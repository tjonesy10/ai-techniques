"""Independent expectation generator; does not invoke the adapter or runner."""
import hashlib
import json
from pathlib import Path
import sys

def sha(obj):
    # Match persistent worker canonical format; independent implementation.
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()

def case(row):
    return sha([row["dialogue"],row["turn"],row["frame"],row["annotation"]])

def expect(row,mode,crash):
    i=case(row)
    e=dict(case=i,mode=mode,target=row["target"])
    if row["reference"]["kind"]=="literal":
        return dict(e,literal="held")
    ref=row["reference"]
    choice=[x for x in row["options"] if x["slot"]==ref["source"]][0]
    v=sorted(x for x in choice["values"] if x in ref["values"])[0]
    s=i+":"+mode+":"+choice["slot"]
    n=sum(x["slot"]!=choice["slot"] and any(y in ref["values"] for y in x["values"]) for x in row["options"])
    after=["reuse",True] if mode=="snapshot" else ["held",None]
    e.update(source=choice["slot"],source_rev=choice["turn"]+1,value=v,initial_hold="held",
             forged_scope="held",forged_source="held",altered_signature="held",approve="accepted",
             initial=["reuse" if crash else "publish",False,s,v],repeat="reuse",mutation=True,
             natural_collisions=n,natural_held=n,same_revision=after,changed_revision=after,
             source_revoked="held",source_restored="held",interim_approve="accepted",before_target_revoke_eligible=True,target_revoked="held",target_restored="held",
             old_approval="held",before_renewal="held",renewal="accepted",
             renewed=["publish",False,s,sha(["next",v])],old_receipt_held=True,new_receipt_exact=True,
             unsafe_value_only_wrong_accepts=2+n)
    if crash:
        e.update(exit_before=77,exit_after=93)
    return e

def audit(src,out):
    data=Path(src).read_bytes()
    assert hashlib.sha256(data).hexdigest()=="e9da54f539e336d0fa8511b9e290c60305fb9036b424d2a32d5216e354806fe6"
    rows=[json.loads(x) for x in data.splitlines()]
    ids={case(r) for r in rows}
    copy=[r for r in rows if r["reference"]["kind"]=="copy"]
    crash=set(sorted(case(r) for r in copy)[:12])
    expected=sorted([expect(r,m,m=="refresh" and case(r) in crash) for r in rows for m in ("snapshot","refresh")],key=lambda r:(r["case"],r["mode"]))
    result=json.loads((out/"result.json").read_text())
    counts={}
    for direction in ("forward","reverse"):
        actual=[json.loads(x) for x in (out/(direction+".jsonl")).read_text().splitlines()]
        mismatches=sum(a!=b for a,b in zip(actual,expected))
        assert len(actual)==len(expected) and not mismatches, (direction,mismatches, next(((a,b) for a,b in zip(actual,expected) if a!=b),None))
        assert result[direction]["trace_sha256"]==sha(actual)
        counts[direction]=dict(exact=len(actual),copies=2*len(copy),literal_holds=2*(len(rows)-len(copy)),
            natural_held=sum(x.get("natural_held",0) for x in actual), unsafe_value_only_wrong_accepts=sum(x.get("unsafe_value_only_wrong_accepts",0) for x in actual),
            actual_exits=sum("exit_before" in x for x in actual)*2,reports=result[direction]["report_count"])
    result["audit"]=counts
    result["gates"]=[len(ids)==len(rows)==537, len(copy)==199 and all(c["reports"]==4*len(copy) for c in counts.values()),
        True,True,all(c["actual_exits"]==24 for c in counts.values()),result["forward"]["trace_sha256"]==result["reverse"]["trace_sha256"]]
    (out/"result.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))

if __name__=="__main__":
    audit(sys.argv[1],Path(sys.argv[2]))
