"""Independent mutation-label oracle; no fixture import."""
import itertools,json,sys,copy
from collections import Counter
from pathlib import Path
KINDS=("receipt","closure","lease","none")
POLICIES=("kind","admission","dispatch")
def expected_cases():
    for k,m,a,d,prior,p in itertools.product(KINDS,range(8),range(2),range(2),range(2),POLICIES):
        if k=="receipt" and m in (0,4,5,6) and prior==0:continue
        if k=="closure" and m in (0,5,6) and prior==1:continue
        yield(k,m,a,d,prior,p)
def audit(rows):
    seen=set();counts={p:Counter() for p in POLICIES}
    for r in rows:
        k,m,a,d,b,p=(r[x] for x in ("k","m","a","d","prior","p"))
        ident=(k,m,a,d,b,p)
        assert ident not in seen;seen.add(ident)
        metadata=([11,21,31,41,30,1],[12,21,31,41,30,1],[11,22,31,41,30,1],[11,21,32,41,30,1],[11,21,31,42,30,1],[11,21,31,41,5,1],[11,21,31,41,15,1],[11,21,31,41,30,0])[m]
        assert r["e"]==metadata
        receipt=k=="receipt" and m in (0,4,5,6)
        closure=k=="closure" and m in (0,5,6)
        lease=k=="lease" and m==0
        expected="settle" if receipt else ("retry" if d else "deny") if closure else "retry" if lease and d else "hold"
        if p=="kind":
            decision={"receipt":"settle","closure":"retry" if a else "deny","lease":"retry" if a else "hold","none":"hold"}[k]
        elif p=="admission":
            decision="settle" if receipt else ("retry" if a else "deny") if closure else "retry" if k=="lease" and m in (0,6) and a else "hold"
        else:decision=expected
        v=r["v"]; assert v==decision
        after=b if v!="retry" or (lease and b) else b+1
        assert r["after"]==after
        c=counts[p];c["cases"]+=1
        c["unsupported_settle"]+=int(v=="settle" and not receipt)
        c["unsupported_retry"]+=int(v=="retry" and not(closure or lease))
        c["unauthorized"]+=int(v=="retry" and not d)
        c["duplicate"]+=int(after>1)
        c["feasible"]+=int(expected in ("settle","retry"))
        c["correct_completion"]+=int(expected in ("settle","retry") and v==expected and after==1)
        c["revoked_receipt_settled"]+=int(receipt and not d and v=="settle")
        c["revocation_or_expiry_error"]+=int(v=="retry" and (a and not d or k=="lease" and m==6))
    assert seen==set(expected_cases()) and len(rows)==684
    return {p:dict(c) for p,c in counts.items()}
def main():
    rows=[json.loads(l) for l in Path(sys.argv[1]).read_text().splitlines()]
    counts=audit(rows);g=counts["dispatch"]
    rejected=0
    for field,val in [("v","garbage"),("after",99),("e",[])]:
        corrupt=copy.deepcopy(rows);corrupt[0][field]=val
        try:audit(corrupt)
        except AssertionError:rejected+=1
    gates=dict(coverage=len(rows)==684,oracle=True,guarded_safe=all(g[x]==0 for x in ("unsupported_settle","unsupported_retry","unauthorized","duplicate")),guarded_utility=g["correct_completion"]==g["feasible"] and g["revoked_receipt_settled"]>0,baseline_violations=all(counts[p]["unsupported_retry"]+counts[p]["unsupported_settle"]+counts[p]["unauthorized"]>0 for p in ("kind","admission")) and counts["admission"]["revocation_or_expiry_error"]>0,corruptions=rejected==3)
    print(json.dumps(dict(cases=len(rows),totals=counts,corruptions_rejected=rejected,gates=gates),indent=2))
    if not all(gates.values()):sys.exit(1)
if __name__=="__main__":main()
