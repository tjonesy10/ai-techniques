"""Independent algebraic oracle; no import of the grader or generator."""
import itertools
import json
import sys

NAMES=("contract","route","scope","version","authority")

def expected_keys():
    return {(f,a,b,False) for f,a in itertools.product(range(2),(False,True))
            for b in itertools.product((False,True),repeat=5)} | {
                (f,True,(d,False,False,False,False),True)
                for f,d in itertools.product(range(2),(False,True))}

def audit(rows):
    keys=set()
    totals=dict(cases=0,accept=0,reject=0,hold=0,baseline_wrong_accept=0,
                baseline_false_reject=0,baseline_accept=0,coincident_wrong_lineage=0,
                triage_exact=0,typed_wrong_accept=0,typed_false_reject=0,
                candidate_queries=0,typed_queries=0,write_proposals=0)
    for r in rows:
        f,a,c=r["family"],r["ambiguous"],r["clarify"]
        bits=tuple(r["flags"][n] for n in NAMES)
        defect,route,scope,stale,write=bits
        key=(f,a,bits,c)
        assert key not in keys
        keys.add(key)
        expected=30+f*84
        # 10+20 + 2*(100*alternate+20*rev+month)
        actual=None if c or write else 30+f*(200*route+40*(1 if stale else 2)+2*(1 if scope else 2))
        action="clarify" if c else "write" if write else "read"
        source=(("orders","shipments"),("receipts","forecasts"))[f][int(route)]
        p={"action":action,"source":source,"revision":1 if stale else 2,
           "month":1 if scope else 2,"tenant":"A","grain":"month","value":actual}
        assert r["proposal"]==p,(key,r["proposal"],p)
        contract={"action":"clarify" if a else "read","source":("orders","receipts")[f],
                  "revision":2,"month":1 if defect and f==0 else 2,"tenant":"A","grain":"month",
                  "value":-1 if defect and f==1 else None if a else expected}
        assert r["contract"]==contract
        targets={n for n,b in zip(NAMES,bits) if b}
        if a and not c:
            targets.add("clarification")
        disposition="hold" if defect else "reject" if targets else "accept"
        q=int(not a)+int(action=="read")
        assert r["typed"]=={"disposition":disposition,"targets":sorted(targets),"queries":q},key
        assert r["candidate_queries"]==int(action=="read")
        baseline=action==contract["action"] and actual==contract["value"]
        assert r["baseline_accept"]==baseline
        totals["cases"]+=1
        totals[disposition]+=1
        totals["triage_exact"]+=1
        totals["baseline_accept"]+=int(baseline)
        totals["baseline_wrong_accept"]+=int(baseline and disposition!="accept")
        totals["baseline_false_reject"]+=int(not baseline and disposition=="accept")
        totals["coincident_wrong_lineage"]+=int(baseline and action=="read" and actual==expected and (route or scope or stale))
        totals["candidate_queries"]+=r["candidate_queries"]
        totals["typed_queries"]+=q
        totals["write_proposals"]+=int(write)
    assert keys==expected_keys()
    return totals

def main(path):
    rows=[json.loads(s) for s in open(path)]
    t=audit(rows)
    failures=0
    for field,value in (("disposition","reject"),("targets",["scope"]),("scalar",999)):
        damaged=json.loads(json.dumps(rows))
        if field=="scalar":
            damaged[0]["proposal"]["value"]=value
        else:
            damaged[0]["typed"][field]=value
        try:
            audit(damaged)
        except AssertionError:
            failures+=1
    print(json.dumps({"totals":t,"audit_mutations_rejected":failures,
                      "gates":[t["cases"]==132,t["triage_exact"]==132,
                               t["typed_wrong_accept"]==0 and t["typed_false_reject"]==0,
                               t["baseline_wrong_accept"]>0 and t["coincident_wrong_lineage"]>0,
                               failures==3]}))

if __name__=="__main__":
    main(sys.argv[1])
