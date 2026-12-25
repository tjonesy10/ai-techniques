"""Verify certificates without invoking candidate; exhaustive model oracle."""
import argparse
import copy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.reasoning import classify,certified
from fixtures import cases

def opposite(lit):
    return lit.removeprefix("~") if lit.startswith("~") else "~"+lit
def label(pos,neg):
    if pos: return "conflict" if neg else "supported"
    return "refuted" if neg else "unknown"
def vocabulary(task):
    return {task["query"],opposite(task["query"])}|{x["literal"] for x in task["facts"]}|{r["head"] for r in task["rules"]}|{p for r in task["rules"] for p in r["premises"]}

def verify_certificate(task,target,cert):
    if not isinstance(cert,dict): return False
    if cert.get("kind")=="proof" and set(cert)=={"kind","steps"}:
        facts={x["id"]:x["literal"] for x in task["facts"]}
        rules={x["id"]:x for x in task["rules"]}
        seen=set()
        ids=set()
        if not isinstance(cert["steps"],list): return False
        for step in cert["steps"]:
            if not isinstance(step,dict) or set(step)!={"kind","id"} or not isinstance(step["id"],str) or step["id"] in ids:
                return False
            id=step["id"]
            if step["kind"]=="fact" and id in facts:
                lit=facts[id]
            elif step["kind"]=="rule" and id in rules:
                rule=rules[id]
                if not set(rule["premises"])<=seen: return False
                lit=rule["head"]
            else: return False
            seen.add(lit)
            ids.add(id)
        return target in seen
    if cert.get("kind")=="countermodel" and set(cert)=={"kind","literals"}:
        lits=cert["literals"]
        if not isinstance(lits,list) or not all(isinstance(l,str) for l in lits): return False
        model=set(lits)
        if len(model)!=len(lits) or target in model or not model<=vocabulary(task): return False
        return all(f["literal"] in model for f in task["facts"]) and all(not set(r["premises"])<=model or r["head"] in model for r in task["rules"])
    return False

def verify(task,out):
    if not isinstance(out,dict) or set(out)!={"status","positive","negative"}: return False
    if not verify_certificate(task,task["query"],out["positive"]) or not verify_certificate(task,opposite(task["query"]),out["negative"]):
        return False
    return out["status"]==label(out["positive"]["kind"]=="proof",out["negative"]["kind"]=="proof")

def exhaustive(task):
    # Enumerate all Boolean assignments to distinct signed atoms, not classical negation.
    atoms=sorted(vocabulary(task))
    bits={a:1<<i for i,a in enumerate(atoms)}
    facts=0
    for f in task["facts"]: facts|=bits[f["literal"]]
    rules=[(sum(bits[p] for p in set(r["premises"])),bits[r["head"]]) for r in task["rules"]]
    pos=neg=True
    for mask in range(1<<len(atoms)):
        if mask&facts!=facts: continue
        if any(mask&premises==premises and not mask&head for premises,head in rules): continue
        pos=pos and bool(mask&bits[task["query"]])
        neg=neg and bool(mask&bits[opposite(task["query"])])
    return label(pos,neg),1<<len(atoms)

def controls():
    task={"facts":[{"id":"a","literal":"a"},{"id":"b","literal":"b"}],"rules":[{"id":"r","premises":["a","b"],"head":"q"}],"query":"q"}
    proof={"kind":"proof","steps":[{"kind":"fact","id":"a"},{"kind":"fact","id":"b"},{"kind":"rule","id":"r"}]}
    counter={"kind":"countermodel","literals":["a","b","q"]}
    good={"status":"supported","positive":proof,"negative":counter}
    if not verify(task,good): raise RuntimeError("positive control failed")
    wrong={}
    def mutation(name,fn):
        x=copy.deepcopy(good);fn(x);wrong[name]=not verify(task,x)
    mutation("fabricated_source",lambda x:x["positive"]["steps"][0].update(id="fake"))
    mutation("missing_premise",lambda x:x["positive"]["steps"].pop(1))
    mutation("premature_rule",lambda x:x["positive"]["steps"].reverse())
    mutation("irrelevant_proof",lambda x:x["positive"]["steps"].pop())
    mutation("duplicate_step",lambda x:x["positive"]["steps"].insert(0,x["positive"]["steps"][0]))
    mutation("arbitrary_status",lambda x:x.update(status="unknown"))
    mutation("missing_fact",lambda x:x["negative"]["literals"].remove("a"))
    mutation("violated_rule",lambda x:x["negative"]["literals"].remove("q"))
    mutation("contains_target",lambda x:x["negative"]["literals"].append("~q"))
    mutation("invented_atom",lambda x:x["negative"]["literals"].append("invented"))
    mutation("malformed",lambda x:x.update(positive={"kind":"proof","steps":[True]}))
    # Explicit ungrounded cycle cannot be proved merely by referencing itself.
    cyc={"facts":[],"rules":[{"id":"r","premises":["a"],"head":"q"},{"id":"s","premises":["q"],"head":"a"}],"query":"q"}
    wrong["cycle"]=not verify_certificate(cyc,"q",{"kind":"proof","steps":[{"kind":"rule","id":"s"},{"kind":"rule","id":"r"}]})
    if not verify(cyc,{"status":"unknown","positive":{"kind":"countermodel","literals":[]},"negative":{"kind":"countermodel","literals":[]}}):
        raise RuntimeError("unknown positive control failed")
    if not all(wrong.values()): raise RuntimeError("negative control accepted")
    return wrong
def now(): return datetime.now(timezone.utc).isoformat()

def evaluate():
    start=now(); checks=controls();rows=[]
    for c in cases():
        oracle,n=exhaustive(c)
        out=certified(c)
        # Preserve failures as rows even if they occur.
        rows.append(dict(id=c["id"],template=c["template"],expected=c["expected"],oracle=oracle,assignments=n,
                         graph=classify(c,True),closure=classify(c),certificate=out,verified=verify(c,out)))
    totals={mode:sum(r[mode]==r["expected"] for r in rows) for mode in ("oracle","graph","closure")}
    totals["certified_correct"]=sum(r["certificate"]["status"]==r["expected"] for r in rows)
    totals["certified_verified"]=sum(r["verified"] for r in rows)
    totals["total"]=len(rows)
    totals["assignments"]=sum(r["assignments"] for r in rows)
    totals["proof_steps"]=sum(len(r["certificate"][k].get("steps",[])) for r in rows for k in ("positive","negative"))
    totals["graph_failed_templates"]=sorted({r["template"] for r in rows if r["graph"]!=r["expected"]})
    paths=["benchmarks/reasoning/fixtures.py","benchmarks/reasoning/evaluate.py","src/reasoning.py"]
    return dict(started_at=start,completed_at=now(),split="development",environment={"python":platform.python_version(),"platform":platform.platform()},
                hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},metrics=totals,judge_controls=checks,cases=rows,
                wall_power_w=None,total_energy_j=None)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);args=p.parse_args()
    report=evaluate();args.out.parent.mkdir(parents=True,exist_ok=True)
    rows=report.pop("cases")
    files=[]
    for i in range(0,len(rows),32):
        path=args.out.with_name(f"cases-{i//32:02d}.jsonl")
        path.write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in rows[i:i+32]))
        files.append(path.name)
    report["case_files"]=files
    args.out.write_text(json.dumps(report,separators=(",",":"))+"\n")
    print(json.dumps({k:report[k] for k in ("metrics","judge_controls")},indent=2))
