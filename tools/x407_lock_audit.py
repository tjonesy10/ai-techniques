import copy,itertools,json,sys
from collections import Counter

def view(g,n,es):return {"grant":g,"generation":n,"effects":copy.deepcopy(es)}

def audit(rows):
    totals={p:Counter() for p in ("atomic","fenced")}
    keys=set()
    for r in rows:
        p,s,g,v,o,x=(r[k] for k in ("policy","initial","grant","assigned","order","exitmode"))
        key=(p,s,g,v,o,x);assert key not in keys;keys.add(key)
        n=0; es=[["H",1,0]] if s=="historical" else []
        t=totals[p];t["cases"]+=1
        assert r["busy"]==["busy",5] and r["retry"]==["retrying"]
        t["busy"]+=1
        assert r["exitcodes"]==[{"normal":0,"before_commit":71,"after_commit":72}[x],0,0]
        def transition(op):
            nonlocal g,n,es
            if op=="V":
                g=v;return "assigned"
            if op=="P":
                if s!="pending":return "none"
                if not g or n or (p=="fenced" and es):return "blocked"
            if op=="R":
                if (p=="fenced" and es) or (p=="atomic" and s=="historical"):return "settled"
                if not g:return "denied"
                if p=="fenced": n+=1
            es.append([op,g,n]);return "committed"
        before=(g,n,copy.deepcopy(es))
        result=transition(o[0])
        assert r["staged"]==["staged",result,view(g,n,es)]
        if x=="before_commit":
            g,n,es=before;t["rollback"]+=1
            assert r["ack_a"] is None
        elif x=="after_commit":
            t["lost_ack"]+=1;assert r["ack_a"] is None
        else: assert r["ack_a"]==["ack",result,view(g,n,es)]
        result=transition(o[1])
        assert r["ack_b"]==["ack",result,view(g,n,es)]
        assert r["after_two"]==view(g,n,es)
        result=transition(o[2])
        assert r["ack_c"]==["ack",result,view(g,n,es)]
        assert r["final"]==view(g,n,es)
        t["duplicates"]+=max(0,len(es)-1)
        t["unauthorized"]+=sum(not e[1] for e in es)
        if x=="after_commit" and o[0]=="P" and r["staged"][1]=="committed" and p=="fenced":
            t["predecessor_lost_ack_retained"]+=int(es==[["P",1,0]])
    expected=set(itertools.product(("atomic","fenced"),("historical","pending","absent"),(0,1),(0,1),map("".join,itertools.permutations("PRV")),("normal","before_commit","after_commit")))
    assert keys==expected
    return totals

def main():
    rows=[json.loads(l) for l in open(sys.argv[1])]
    totals=audit(rows); f=totals["fenced"]
    rejects=0
    for mutation in range(3):
        bad=copy.deepcopy(rows)
        if mutation==0:bad.pop()
        if mutation==1:bad[0]["busy"]=["busy",0]
        if mutation==2:bad[0]["final"]["generation"]=9
        try:audit(bad)
        except AssertionError:rejects+=1
    gates={"coverage":len(rows)==432,"actual_contention":all(t["busy"]==216 for t in totals.values()),
           "crash_modes":all(t["rollback"]==72 and t["lost_ack"]==72 for t in totals.values()),
           "fenced_safety":f["duplicates"]==f["unauthorized"]==0,
           "baseline_counterexample":totals["atomic"]["duplicates"]>0,
           "lost_ack_retention":f["predecessor_lost_ack_retained"]>0,"corruptions":rejects==3}
    print(json.dumps({"cases":len(rows),"totals":totals,"corruptions_rejected":rejects,"gates":gates},indent=2))
    assert all(gates.values())
if __name__=="__main__":main()
