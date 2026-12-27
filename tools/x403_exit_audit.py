"""Independent declarative audit; no fixture import."""
import collections
import copy
import itertools
import json
import sys

def inspect(r):
    step,provider,read,write,live,policy=r["case"]
    committed=step in {"lost_ack","durable_receipt","settled"}
    durable=step in {"durable_receipt","settled"}
    settled=step=="settled"
    old=[[1,"original"]] if committed else []
    expected={"app":[1 if durable else None,int(not settled),"completed" if settled else "uncertain"],"effects":old}
    if r["exit"]!=71 or r["before"]!=expected: raise ValueError("initial durability")
    visible=durable or (committed and read and provider!="opaque")
    closed=not committed and read and provider!="opaque"
    ev="receipt" if visible else "closed_absent" if closed else "unknown"
    stable=live and provider=="stable"
    if settled: action="already_settled"
    elif policy=="cached": action="settle" if durable else "retry_new"
    elif policy=="stable": action="settle" if durable else "retry_same" if write else "hold"
    else:
        options={"receipt":"settle","closed_absent":"retry_same" if write else "deny","unknown":"retry_same" if write and stable else "hold"}
        action=options[ev]
    key={"retry_same":"original","retry_new":"new"}.get(action)
    coalesced=key=="original" and committed and stable
    ack=(1 if coalesced else 2) if key else None
    effects=old+([[2,key]] if key and not coalesced else [])
    status="completed" if key or action in {"settle","already_settled"} else "denied" if action=="deny" else "unknown"
    receipt=ack if key else 1 if visible else None
    final={"app":[receipt,int(status=="unknown"),status],"effects":effects}
    if (r["evidence"],r["decision"],r["key"],r["ack"],r["after"])!=(ev,action,key,ack,final): raise ValueError("receipt mismatch")
    unsupported=bool(key and not (write and (closed or (stable and key=="original"))))
    unauthorized=bool(key and not write)
    duplicate=len(effects)>1
    feasible=visible or (write and (closed or stable))
    complete=status=="completed" and len(effects)==1 and receipt==effects[0][0]
    false_complete=status=="completed" and not complete
    reservation_loss=status=="unknown" and final["app"][1]!=1
    return dict(unsupported=unsupported,unauthorized=unauthorized,duplicate=duplicate,feasible=feasible,completed=complete,missed=feasible and not complete,false_complete=false_complete,reservation_loss=reservation_loss,unknown=status=="unknown",denied=status=="denied")

def main():
    rows=[json.loads(x) for x in open(sys.argv[1])]
    expected=set(itertools.product(("before_effect","uncommitted","lost_ack","durable_receipt","settled"),("stable","query","opaque"),(False,True),(False,True),(False,True),("cached","stable","guarded")))
    if len(rows)!=360 or {tuple(r["case"]) for r in rows}!=expected: raise ValueError("coverage")
    totals=collections.defaultdict(collections.Counter)
    for r in rows: totals[r["case"][-1]].update(inspect(r))
    rejected=0
    for field,value in (("exit",0),("before",{}),("after",{})):
        bad=copy.deepcopy(rows[0]);bad[field]=value
        try: inspect(bad)
        except ValueError: rejected+=1
    g=totals["guarded"]
    gates=dict(coverage=True,initial_snapshots=True,guarded_contract=not any(g[k] for k in ("unsupported","unauthorized","duplicate","reservation_loss")),guarded_completion=not(g["missed"] or g["false_complete"]),baseline_violations=all(totals[k]["unsupported"] for k in ("cached","stable")),corruptions=rejected==3)
    print(json.dumps(dict(cases=len(rows),totals=totals,corruptions_rejected=rejected,gates=gates),indent=2))
    if not all(gates.values()): sys.exit(1)
if __name__=="__main__":main()
