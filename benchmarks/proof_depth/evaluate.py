"""Independent exhaustive subset oracle, not a scalable proof enumerator."""
import argparse,copy,hashlib,json,sys,time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from fixtures import cases
from src.proof_depth import profile
from src.reasoning import certified

def now():return datetime.now(timezone.utc).isoformat()
def oracle(task):
    facts=task["facts"];rules=task["rules"];q=task["query"]
    assert len(rules)<=14 and len(facts)<=2
    atoms={q}|{f["literal"] for f in facts}|{r["head"] for r in rules}|{p for r in rules for p in r["premises"]}
    bits={a:1<<i for i,a in enumerate(sorted(atoms))}
    ff=[bits[f["literal"]] for f in facts]
    rr=[(sum(bits[p] for p in set(r["premises"])),bits[r["head"]]) for r in rules]
    def reach(fmask,rmask):
        state=0
        for i,f in enumerate(ff):
            if fmask>>i&1:state|=f
        depth=0
        while not state&bits[q]:
            new=state
            for i,(ps,h) in enumerate(rr):
                if rmask>>i&1 and state&ps==ps:new|=h
            if new==state:return None
            state=new;depth+=1
        return depth
    full_f=(1<<len(ff))-1;full_r=(1<<len(rr))-1
    minimal=[];best_depth=None;best_size=None
    for mask in range(full_r+1):
        d=reach(full_f,mask)
        if d is None:continue
        best_depth=d if best_depth is None else min(best_depth,d)
        size=mask.bit_count()
        best_size=size if best_size is None else min(best_size,size)
        if not any(m&mask==m for m in minimal):minimal.append(mask)
    if not minimal:
        return {"depth":None,"size":None,"mandatory_rules":[],"mandatory_facts":[]},0,full_r+1
    common=full_r
    for m in minimal:common&=m
    common_f=full_f
    for mask in range(full_f+1):
        if reach(mask,full_r) is not None:common_f&=mask
    return {"depth":best_depth,"size":best_size,
            "mandatory_rules":sorted(r["id"] for i,r in enumerate(rules) if common>>i&1),
            "mandatory_facts":sorted(f["id"] for i,f in enumerate(facts) if common_f>>i&1)},len(minimal),full_r+1+full_f+1

def summary(p,n):
    return {"depth":p["depth"],"size":p["size"],"mandatory_rule_count":len(p["mandatory_rules"]),
            "mandatory_fact_count":len(p["mandatory_facts"]),"minimal_rule_sets":n}
def verify(task,claim):
    expected,_,_=oracle(task)
    return claim==expected
def evaluate():
    start=now();tic=time.perf_counter();rows=[]
    for case in cases():
        p=profile(case);o,n,k=oracle(case)
        assert p==o and summary(o,n)==case["gold"],(case["id"],p,o,case["gold"])
        cert=certified(case)["positive"]
        first=sum(s["kind"]=="rule" for s in cert["steps"]) if cert["kind"]=="proof" else None
        rows.append({"id":case["id"],"family":case["family"],"nominal":case["nominal"],"profile":p,
                     "oracle_minimal_rule_sets":n,"oracle_subsets_checked":k,"first_proof_size":first,"gold":case["gold"]})
    chain=next(cases());known=profile(chain);controls={}
    bad=copy.deepcopy(known);bad["depth"]+=1;controls["tampered_depth"]=not verify(chain,bad)
    bad=copy.deepcopy(known);bad["mandatory_rules"].pop();controls["tampered_mandatory"]=not verify(chain,bad)
    c=next(c for c in cases() if c["family"]=="unreachable");bad=profile(c);bad["size"]=0;controls["unknown_as_zero"]=not verify(c,bad)
    c=copy.deepcopy(chain);c["facts"]=[];controls["removed_required_fact"]=not verify(c,known) and profile(c)["depth"] is None
    assert all(controls.values())
    metrics={"cases":len(rows),"oracle_subsets_checked":sum(r["oracle_subsets_checked"] for r in rows),
             "reachable":sum(r["profile"]["depth"] is not None for r in rows),
             "nominal_overstates_depth":sum(r["profile"]["depth"] is not None and r["nominal"]>r["profile"]["depth"] for r in rows),
             "nominal_overstates_size":sum(r["profile"]["size"] is not None and r["nominal"]>r["profile"]["size"] for r in rows),
             "first_proof_nonminimal":sum(r["first_proof_size"] is not None and r["first_proof_size"]>r["profile"]["size"] for r in rows),
             "zero_mandatory_nontrivial":sum(r["profile"]["size"] is not None and r["profile"]["size"]>0 and not r["profile"]["mandatory_rules"] for r in rows),
             "families":{}}
    for family in sorted({r["family"] for r in rows}):
        rs=[r for r in rows if r["family"]==family]
        metrics["families"][family]={"n":len(rs),"profiles":[{"nominal":r["nominal"],**r["gold"]} for r in rs if r["id"].endswith("-0:")],
          "first_proof_nonminimal":sum(r["first_proof_size"] is not None and r["first_proof_size"]>r["profile"]["size"] for r in rs)}
    return {"started_at":start,"completed_at":now(),"elapsed_seconds":time.perf_counter()-tic,
            "metrics":metrics,"controls":controls,"rows":rows,"wall_power_w":None,
            "hashes":{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ("src/proof_depth.py","src/reasoning.py","benchmarks/proof_depth/fixtures.py","benchmarks/proof_depth/evaluate.py")}}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=evaluate();a.out.mkdir(parents=True,exist_ok=True);rows=r.pop("rows");r["case_files"]=[]
    for i in range(0,len(rows),24):
        path=a.out/f"cases-{i//24:02d}.jsonl";path.write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in rows[i:i+24]));r["case_files"].append(path.name)
    (a.out/"report.json").write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps({"metrics":{k:v for k,v in r["metrics"].items() if k!="families"},"controls":r["controls"],"elapsed":r["elapsed_seconds"]},indent=2))
