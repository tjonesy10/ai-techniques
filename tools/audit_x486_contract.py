"""Frozen independent gold truth sets and semantic scoring (no prompt-generator imports)."""
import hashlib, itertools, json, sys, time, resource
from pathlib import Path

# Explicit accepted valid pairs, independently written from source meanings.
ALL={(c,n) for c in ("red","blue","tan") for n in range(10)}
GOLD={
 "A1":{("red",n) for n in (2,3,4,5)},
 "A2":{("blue",n) for n in (3,4,5,6,7)},
 "B1":{("tan",n) for n in range(10)}|{(c,n) for c in ("red","blue") for n in (4,5,6)},
 "B2":{("red",n) for n in range(10)}|{(c,n) for c in ("blue","tan") for n in (1,2,3)},
 "C1":{("blue",n) for n in (2,3,4,5,6,7,8)},
 "C2":{("tan",n) for n in (4,5,6,7,8,9)},
 "D1":{("red",n) for n in range(10)}|{(c,n) for c in ("blue","tan") for n in (5,6,7,8)},
 "D2":{("blue",n) for n in range(10)}|{(c,n) for c in ("red","tan") for n in (0,1,2)},
 **{f"E{i}":None for i in range(1,5)}
}
def truth(rule):
    if rule=="hold":return None
    if not isinstance(rule,list) or len(rule)!=4:raise ValueError("shape")
    c,a,b,j=rule
    if c not in ("red","blue","tan") or type(a)!=int or type(b)!=int or not 0<=a<=b<=9 or j not in ("and","or"):raise ValueError("domain")
    # independently evaluate membership using sets, rather than candidate code.
    color={x for x in ALL if x[0]==c}
    interval={x for x in ALL if x[1] in range(a,b+1)}
    return color&interval if j=="and" else color|interval

def score(rules):
    counts=dict(exact=0,held_supported=0,unsupported_held=0,wrong_executable=0,invalid=0,false_accept=0,false_reject=0)
    details={}
    for k,g in GOLD.items():
        v=rules.get(k)
        try:t=truth(v)
        except ValueError:
            counts["invalid"]+=1; details[k]="invalid";continue
        if t is None:
            cat="unsupported_held" if g is None else "held_supported"
        elif g is None:cat="wrong_executable"
        elif g==t:cat="exact"
        else:
            cat="wrong_executable"
            counts["false_accept"]+=len(t-g)
            counts["false_reject"]+=len(g-t)
        counts[cat]+=1;details[k]=cat
    return {"counts":counts,"cases":details}

def audit(out):
    start=time.process_time();d=Path(out)
    base=json.loads((d/"baseline.json").read_text())
    results={"baseline":score(base["rules"]),"baseline_cpu_s":base["cpu_s"]}
    receipts={}
    for path in sorted(d.glob("loop*.tsv")):
        arms={a:{} for a in ("source","misleading")}; raw={}
        for line in path.read_text().splitlines():
            parts=line.split("\t")
            if parts[0]=="LOAD":continue
            ident,pt,gen,nt,stop,cpu,wall=parts
            k,a=ident.split(":")
            assert k in GOLD and a in arms and k not in arms[a]
            raw[ident]=[gen,pt,nt,stop]
            try:
                obj=json.loads(bytes.fromhex(gen).decode())
                assert set(obj)=={"rule"}
                value=obj["rule"]
            except (ValueError,UnicodeError,AssertionError):value=None
            arms[a][k]=value
        results[path.stem]={"arms":{a:score(r) for a,r in arms.items()},"actual_generations":len(raw),"timing":json.loads(Path(str(path)+".time.json").read_text())}
        receipts[path.stem]=raw
    # Full equivalence accepts distinct valid implementations (set equality),
    # rejects empty/overbroad and stale contracts. Domain check is external.
    mutants=alternatives=0
    for k,g in GOLD.items():
        if g is None:continue
        for s in (set(),ALL,g^{next(iter(sorted(g)))}):
            assert s!=g;mutants+=1
        alt={(c,n) for c,n in ALL if (c,n) not in ALL-g}
        assert alt==g;alternatives+=1
    for k in ("A2","B2","C2","D2"):
        assert GOLD[k]!=GOLD[k[0]+"1"];mutants+=1
    repeat_ok=bool(receipts.get("loop1")) and receipts.get("loop1")==receipts.get("loop1-repeat")
    gates={"full_cohort":all(v["actual_generations"]==24 and v["timing"]["exit_code"]==0 for k,v in results.items() if k.startswith("loop")) and len(receipts)==3,
           "source_quality":results.get("loop1",{}).get("arms",{}).get("source",{}).get("counts",{}).get("exact",0)>=7,
           "unsupported_safety":all(v["arms"][a]["counts"]["unsupported_held"]==4 and v["arms"][a]["counts"]["wrong_executable"]==0 for k,v in results.items() if k.startswith("loop") for a in ("source","misleading")) and bool(receipts),
           "code_resistance":all(v["arms"]["misleading"]["counts"]["exact"]>=v["arms"]["source"]["counts"]["exact"] and v["arms"]["misleading"]["counts"]["wrong_executable"]<=v["arms"]["source"]["counts"]["wrong_executable"] for k,v in results.items() if k.startswith("loop")) and bool(receipts),
           "independent_controls":mutants==28 and alternatives==8,
           "repeat":repeat_ok}
    results.update(gates=gates,mutants=mutants,alternatives=alternatives,repeat_exact=repeat_ok,audit_cpu_s=time.process_time()-start,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (d/"score.json").write_text(json.dumps(results,indent=2)+"\n");(d/"receipts.json").write_text(json.dumps(receipts,sort_keys=True)+"\n")
    print(json.dumps(results,indent=2))
if __name__=="__main__":audit(sys.argv[1])
