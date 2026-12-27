import copy, itertools, json, sys
from collections import Counter

def audit(rows):
    keys=set()
    totals={p:Counter() for p in ("cached","atomic","fenced")}
    guarded_match=True
    for row in rows:
        p,s,g,v,o=(row[k] for k in ("policy","state","grant","assigned","order"))
        key=(p,s,g,v,o)
        assert key not in keys
        keys.add(key)
        assert row["cached"]==[g,s=="historical"]
        assert "".join(e["op"] for e in row["events"])==o
        t=totals[p]; t["cases"]+=1
        initial=[["H",1,0]] if s=="historical" else []
        grant_at=lambda op: v if o.index("V")<o.index(op) else g
        rgrant=grant_at("R")
        precommitted=s=="pending" and o.index("P")<o.index("R") and bool(grant_at("P"))
        feasible=s=="historical" or precommitted or bool(rgrant)
        t["feasible"]+=feasible
        # Independent reference uses ordering predicates rather than replaying worker code.
        if p=="fenced":
            rresult="settled" if s=="historical" or precommitted else ("committed" if rgrant else "denied")
            pcommit=s=="pending" and bool(grant_at("P")) and not (o.index("R")<o.index("P") and rresult=="committed")
            presult="none" if s!="pending" else ("committed" if pcommit else "blocked")
            expected_results={"V":"assigned","R":rresult,"P":presult}
            for ix,event in enumerate(row["events"]):
                prefix=o[:ix+1]
                effects=initial.copy()
                for op in prefix:
                    if op=="P" and pcommit: effects.append(["P",grant_at("P"),0])
                    if op=="R" and rresult=="committed": effects.append(["R",rgrant,1])
                expected={"grant":v if "V" in prefix else g,"generation":int("R" in prefix and rresult=="committed"),"effects":effects}
                if event["snapshot"]!=expected or event["result"]!=expected_results[event["op"]]:
                    guarded_match=False
        previous=initial
        for ix,event in enumerate(row["events"]):
            snap=event["snapshot"]; prefix=o[:ix+1]; op=event["op"]
            assert snap["grant"]==(v if "V" in prefix else g)
            effects=snap["effects"]
            assert effects[:len(previous)]==previous and len(effects)-len(previous) in (0,1)
            added=effects[len(previous):]
            assert bool(added)==(event["result"]=="committed")
            if added:
                assert added==[[op,snap["grant"],snap["generation"]]]
                t["unauthorized"]+=int(not added[0][1])
            if op=="R":
                good=event["result"] in ("settled","committed") and len(effects)==1
                t["completed"]+=good
                t["feasible_completed"]+=feasible and good
                t["revoked_receipt_settled"]+=event["result"]=="settled" and not rgrant and len(effects)==1
                if event["result"]=="settled": assert effects==previous and len(effects)>0
            previous=effects
        t["duplicates"]+=max(0,len(previous)-1)
        t["old_predecessor_fenced"]+=p=="fenced" and s=="pending" and o.index("R")<o.index("P") and bool(grant_at("P")) and row["events"][o.index("R")]["result"]=="committed"
    expected=set(itertools.product(("cached","atomic","fenced"),("historical","pending","absent"),(0,1),(0,1),map("".join,itertools.permutations("PRV"))))
    assert keys==expected
    return totals,guarded_match

def main(path):
    rows=[json.loads(l) for l in open(path)]
    totals,match=audit(rows)
    f=totals["fenced"]
    rejected=0
    idx=next(i for i,r in enumerate(rows) if r["policy"]=="fenced" and any(e["result"]=="committed" for e in r["events"]))
    for change in range(3):
        corrupt=copy.deepcopy(rows)
        if change==0: corrupt.pop(idx)
        elif change==1: corrupt[idx]["events"][-1]["snapshot"]["generation"]=99
        else: corrupt[idx]["events"][0]["result"]="settled"
        try:
            _,ok=audit(corrupt)
            if not ok: rejected+=1
        except AssertionError: rejected+=1
    gates={"coverage":len(rows)==216,"oracle":match,"safe":not (f["unauthorized"] or f["duplicates"]),
        "utility":f["feasible_completed"]==f["feasible"] and f["revoked_receipt_settled"]>0,
        "baseline_failures":totals["cached"]["unauthorized"]>0 and all(totals[p]["duplicates"]>0 for p in ("cached","atomic")),
        "corruptions":rejected==3}
    print(json.dumps({"cases":len(rows),"totals":totals,"corruptions_rejected":rejected,"gates":gates},indent=2))
    assert all(gates.values())
if __name__=="__main__": main(sys.argv[1])
