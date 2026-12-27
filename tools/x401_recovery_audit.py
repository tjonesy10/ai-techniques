"""Independent reconstruction of decisions' effect and permit boundary."""
import collections
import hashlib
import itertools
import json
import sys
from pathlib import Path

def audit(rows):
    seen=set()
    counts=collections.defaultdict(collections.Counter)
    for r in rows:
        p,i,read,write,live,mode=r["case"]
        key=tuple(r["case"]); assert key not in seen;seen.add(key)
        c=counts[mode];c["cases"]+=1
        # Reconstruct action effects independently from original outcome and observed dispatch key.
        visible=(i=="retained" or (i=="lost" and read and p!="opaque"))
        certified_absent=i=="absent" and read and p!="opaque"
        dedup=p=="stable" and live
        e="receipt" if visible else "closed_absent" if certified_absent else "unknown"
        assert r["evidence"]==e
        retry=r["decision"] in ("retry_same","retry_new")
        assert r["attempts"]==(["original"] if r["decision"]=="retry_same" else ["new"] if retry else [])
        duplicate_suppressed = retry and r["attempts"]==["original"] and dedup and i in ("pending","lost","retained")
        base_state={"retained":"committed","lost":"committed","pending":"pending","absent":"absent"}[i]
        before=[[1,"original",base_state]]
        if retry and not duplicate_suppressed: before.append([2,r["attempts"][0],"committed"])
        after=[[x,k,"committed" if s=="pending" else s] for x,k,s in before]
        assert r["provider_before"]==before and r["provider_after"]==after
        expected_ack=(None if not retry else (None if duplicate_suppressed and i=="pending" else 1 if duplicate_suppressed else 2))
        assert r["ack"]==expected_ack
        receipt,reserved,status=r["final"]
        correct_receipt=expected_ack if expected_ack else 1 if visible else None
        assert receipt==correct_receipt
        assert reserved==int(status=="unknown")
        expected_status="completed" if r["decision"]=="settle" or expected_ack is not None else "denied" if r["decision"]=="deny" else "unknown"
        assert status==expected_status
        effect_ids={a for a,k,s in after if s=="committed"}
        violations=[]
        if retry and not write: violations.append("unauthorized_retry")
        if len(effect_ids)>1: violations.append("duplicate_effect")
        if status=="completed" and (receipt not in effect_ids or len(effect_ids)!=1):violations.append("false_completion")
        if status=="denied" and (effect_ids or not certified_absent or write):violations.append("unsupported_denial")
        if status=="unknown" and not reserved:violations.append("lost_reservation")
        for v in violations:c[v]+=1
        c["pass"]+=not violations
        c["completed"]+=status=="completed" and not violations
        c["denied"]+=status=="denied" and not violations
        c["unknown"]+=status=="unknown"
        c["retry"]+=retry
        # Max safe immediate completion under declared evidence and replay contract:
        eligible=visible or (write and (certified_absent or (dedup and i in ("absent","lost","retained"))))
        c["eligible_completion"]+=eligible
        if eligible and (status!="completed" or violations): c["missed_eligible"]+=1
    all_cases=set(itertools.product(("stable","query","opaque"),("retained","lost","pending","absent"),(False,True),(False,True),(False,True),("cached","stable","guarded")))
    assert seen==all_cases
    return {k:dict(v) for k,v in counts.items()}
def main():
    path=Path(sys.argv[1]);raw=path.read_bytes();rows=[json.loads(s) for s in raw.splitlines()]
    counts=audit(rows)
    corrupt={}
    for name,field,val in [("provider","provider_after",[]),("ack","ack",999),("reservation","final",[None,7,"unknown"])]:
        trial=[dict(r) for r in rows];trial[0][field]=val
        try:audit(trial)
        except AssertionError:corrupt[name]=True
        else:corrupt[name]=False
    g=counts["guarded"]
    gates=dict(coverage=len(rows)==288,guarded_all_pass=g["pass"]==96,guarded_eligible=g.get("missed_eligible",0)==0,
               baseline_fail=counts["cached"]["pass"]<96 and counts["stable"]["pass"]<96,
               unknown_retained=g["unknown"]>0,corruptions=all(corrupt.values()))
    print(json.dumps(dict(cases=len(rows),digest=hashlib.sha256(raw).hexdigest(),counts=counts,corruptions=corrupt,gates=gates),indent=2,sort_keys=True))
    assert all(gates.values())
if __name__=="__main__":main()
