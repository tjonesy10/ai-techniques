import copy,itertools,json,sys
from collections import Counter

def audit(data):
    seen=set()
    totals={p:Counter() for p in ("key","scoped","bound")}
    for row in data:
        p,s,ga,gb,rev,x=(row[k] for k in ("policy","scenario","ga","gb","reverse","exitmode"))
        ident=(p,s,ga,gb,rev,x);assert ident not in seen;seen.add(ident)
        a=("A","k","p","P")
        b=("B" if s=="foreign" else "A","j" if s=="different_key" else "k","q" if s=="conflict" else "p","R")
        reqs=[a,b] if not rev else [b,a]
        assert row["requests"]==[list(q) for q in reqs]
        assert row["busy"]==["busy",5] and row["retry"]==["retrying"]
        assert row["exitcodes"]==[{"normal":0,"before":71,"after":72}[x],0]
        t=totals[p];t["cases"]+=1;t[x]+=1;t["busy"]+=1
        effects=[]
        def expected(q):
            for e in effects:
                if e[1]==q[1] and (p=="key" or e[0]==q[0]):
                    if p=="bound" and e[2]!=q[2]:return ["conflict",None]
                    return ["settled",e.copy()]
            grant=ga if q[0]=="A" else gb
            if grant:
                e=list(q)+[grant];effects.append(e)
                return ["committed",e.copy()]
            return ["denied",None]
        r=expected(reqs[0]);assert row["staged"]==["staged",r,effects]
        if x=="normal":assert row["ack_a"]==["ack",r,effects]
        else:
            assert row["ack_a"] is None
            if x=="before":effects=[]
        r=expected(reqs[1]);assert row["ack_b"]==["ack",r,effects]
        assert row["final"]==effects
        if r[0]=="settled":
            t["valid_replay"]+=int(r[1][:3]==list(reqs[1][:3]))
            t["foreign_settlement"]+=int(r[1][0]!=reqs[1][0])
            t["payload_mismatch"]+=int(r[1][2]!=reqs[1][2])
            if x=="after" and r[1][:3]==list(reqs[1][:3]):t["lost_ack_reconciled"]+=1
        t["conflicts_rejected"]+=int(r[0]=="conflict")
        t["unauthorized"]+=sum(not (ga if e[0]=="A" else gb) for e in effects)
        t["duplicate"]+=len(effects)-len({(e[0],e[1]) for e in effects})
        # reference legitimate independent effects must proceed if not crashed beforehand.
        if s in ("foreign","different_key"):
            wanted=sum((ga if q[0]=="A" else gb) and (i!=0 or x!="before") for i,q in enumerate(reqs))
            t["missed_independent"]+=max(0,wanted-len(effects))
    assert seen==set(itertools.product(("key","scoped","bound"),("identical","conflict","foreign","different_key"),(0,1),(0,1),(0,1),("normal","before","after")))
    return totals

def main():
    data=[json.loads(l) for l in open(sys.argv[1])]
    totals=audit(data);b=totals["bound"];rejects=0
    for mutation in range(4):
        bad=copy.deepcopy(data)
        if mutation==0:bad.pop()
        if mutation==1:bad[0]["busy"]=["busy",0]
        if mutation==2:bad[0]["final"]=[["B","k","p","P",1]]
        if mutation==3:bad[0]["requests"][0][2]="other"
        try:audit(bad)
        except AssertionError:rejects+=1
    gates={"coverage":len(data)==288,"contention":all(t["busy"]==96 for t in totals.values()),
           "crashes":all(t["before"]==t["after"]==32 for t in totals.values()),
           "scope_and_payload":b["foreign_settlement"]==b["payload_mismatch"]==b["missed_independent"]==0,
           "safety":b["unauthorized"]==b["duplicate"]==0,
           "baseline_counterexamples":totals["key"]["foreign_settlement"]>0 and totals["key"]["missed_independent"]>0 and totals["scoped"]["payload_mismatch"]>0,
           "positive_recovery":b["lost_ack_reconciled"]>0 and b["conflicts_rejected"]>0,"corruption":rejects==4}
    print(json.dumps(dict(totals=totals,gates=gates,corruptions_rejected=rejects),indent=2))
    assert all(gates.values())
if __name__=="__main__":main()
