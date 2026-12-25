"""Independent expected labels and resource recount of recorded X44 outputs."""
import collections,copy,json,sys
from pathlib import Path
LABELS={"plain":"B","paraphrase":"B","same_text":"B","retract":"hold","reverse":"A","missing":"hold","tamper":"hold","equivocation":"B"}
POLICIES={"naive_full","text_dedup","exact_flat","inventory_flat","exact_nested","inventory_nested"}
def verify(rows):
    expect={(g,m,p) for g in (2,4,8,16) for m in LABELS for p in (0,256)}
    seen=set(); stats={}
    for row in rows:
        k=row["groups"],row["mode"],row["padding"]
        assert k in expect and k not in seen;seen.add(k)
        gold=LABELS[k[1]];assert row["gold"]==gold
        assert set(row["policies"])==POLICIES
        for policy,r in row["policies"].items():
            assert r["decision"] in ("A","B","hold")
            assert r["correct"]==(r["decision"]==gold)
            assert all(type(r[x]) is int and r[x]>=0 for x in ("wire_bytes","messages","record_deliveries","control_bytes"))
            assert 0<r["control_bytes"]<r["wire_bytes"]
            # independently count protocol messages: 2 workers per group, extra
            # hop per group nested; one manifest, then one or three per edge.
            edges=k[0]*(3 if policy.endswith("nested") else 2)
            assert r["messages"]==1+edges*(3 if policy.startswith("inventory") else 1)
            if policy.startswith(("exact","inventory")):assert r["decision"]==gold
            s=stats.setdefault((policy,k[2]),collections.Counter());s.update({a:r[a] for a in ("wire_bytes","messages","record_deliveries","control_bytes")});s["correct"]+=r["correct"];s["cases"]+=1
    assert seen==expect
    return {f"{p}/padding-{n}":dict(s) for (p,n),s in sorted(stats.items())}
def main():
    rows=json.loads(Path(sys.argv[1]).read_text());stats=verify(rows);n=0
    for mutation in ("missing","wrong_gold","wrong_receipt","wrong_cost","wrong_decision"):
        bad=copy.deepcopy(rows)
        if mutation=="missing":bad.pop()
        elif mutation=="wrong_gold":bad[0]["gold"]="A"
        elif mutation=="wrong_receipt":bad[0]["policies"]["exact_flat"]["correct"]=False
        elif mutation=="wrong_cost":bad[0]["policies"]["inventory_flat"]["messages"]=0
        else:bad[0]["policies"]["exact_flat"].update(decision="A",correct=False)
        try:verify(bad)
        except AssertionError:n+=1
        else:raise AssertionError(mutation)
    print(json.dumps({"worlds":len(rows),"outcomes":len(rows)*len(POLICIES),"stats":stats,"negative_controls_rejected":n},indent=2))
if __name__=="__main__":main()
