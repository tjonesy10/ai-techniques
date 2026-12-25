"""Independent finite-model entailment check; fixture gold is pre-authored."""
import argparse,copy,hashlib,json,sys,time
from datetime import datetime,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from fixtures import cases
from src.trace_gate import audit

def now():return datetime.now(timezone.utc).isoformat()
def neg(l):return l[1:] if l.startswith("~") else "~"+l
def entails(facts,rules,claim):
    atoms=sorted(set(facts)|{claim}|{h for ps,h in rules}|{p for ps,h in rules for p in ps})
    positions={a:1<<i for i,a in enumerate(atoms)}
    required=sum(positions[a] for a in set(facts));target=positions[claim]
    conditions=[(sum(positions[p] for p in set(ps)),positions[h]) for ps,h in rules]
    for mask in range(1<<len(atoms)):
        if mask&required!=required:continue
        if any(mask&ps==ps and not mask&h for ps,h in conditions):continue
        if not mask&target:return False
    return True
def global_status(facts,rules,claim):
    p=entails(facts,rules,claim);n=entails(facts,rules,neg(claim))
    return {(True,True):"conflict",(True,False):"supported",(False,True):"refuted",(False,False):"unknown"}[p,n]
def oracle(task):
    facts={f["id"]:f["literal"] for f in task["facts"]}
    rules={r["id"]:(r["premises"],r["head"]) for r in task["rules"]}
    original=list(facts.values());rr=list(rules.values())
    seen=set(facts)|set(rules);answers=[]
    for s in task["trace"]:
        sid,claim,cites=s["id"],s["claim"],s["cites"]
        if sid in seen:raise ValueError("duplicate ID")
        seen.add(sid)
        truth=global_status(original,rr,claim)
        if truth!="supported":v=truth
        elif len(set(cites))!=len(cites) or any(c not in facts and c not in rules for c in cites):v="invalid_reference"
        elif entails([facts[c] for c in cites if c in facts],[rules[c] for c in cites if c in rules],claim):
            v="accepted";facts[sid]=claim
        else:v="jump"
        answers.append(v)
    return {"verdicts":answers,"first_error":next((i for i,x in enumerate(answers) if x!="accepted"),None),
            "final_status":global_status(original,rr,task["query"])}
def verify(task, supplied):return supplied==oracle(task)
def evaluate():
    start=now();rows=[];controls={}
    for case in cases():
        g=audit(case);base=audit(case,global_only=True);gold=oracle(case)
        assert gold["verdicts"]==case["gold"] and verify(case,g),(case["id"],gold,g)
        rows.append({"id":case["id"],"gold":gold,"trace_gate":g,"global_only":base})
    c=next(cases());good=audit(c)
    bad=copy.deepcopy(c);bad["trace"][0]["cites"].append("invented")
    controls["fabricated_source"]=audit(bad)["verdicts"][0]=="invalid_reference" and not verify(bad,good)
    bad=copy.deepcopy(c);bad["trace"][1]["id"]=bad["trace"][0]["id"]
    for fn in (audit,oracle):
        try:fn(bad)
        except ValueError:controls["duplicate_id_"+fn.__name__]=True
        else:controls["duplicate_id_"+fn.__name__]=False
    bad=copy.deepcopy(good);bad["verdicts"][0]="jump"
    controls["tampered_verdict"]=not verify(c,bad)
    assert all(controls.values())
    total=sum(len(r["gold"]["verdicts"]) for r in rows)
    metrics={"traces":len(rows),"steps":total,"invalid_gold_steps":sum(v!="accepted" for r in rows for v in r["gold"]["verdicts"]),
             "final_answer_only_accepts":sum(r["gold"]["final_status"]=="supported" for r in rows),
             "final_answer_only_false_trace_accepts":sum(r["gold"]["final_status"]=="supported" and r["gold"]["first_error"] is not None for r in rows)}
    for mode in ("trace_gate","global_only"):
        metrics[mode]={"exact_verdict_traces":sum(r[mode]["verdicts"]==r["gold"]["verdicts"] for r in rows),
                       "exact_first_error":sum(r[mode]["first_error"]==r["gold"]["first_error"] for r in rows),
                       "exact_steps":sum(a==b for r in rows for a,b in zip(r[mode]["verdicts"],r["gold"]["verdicts"])),
                       "false_admissions":sum(a=="accepted" and b!="accepted" for r in rows for a,b in zip(r[mode]["verdicts"],r["gold"]["verdicts"]))}
    return {"started_at":start,"completed_at":now(),"metrics":metrics,"controls":controls,"rows":rows,
            "hashes":{p:hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in ("src/trace_gate.py","src/reasoning.py","benchmarks/trace_audit/fixtures.py","benchmarks/trace_audit/evaluate.py")},
            "wall_power_w":None}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    r=evaluate();a.out.mkdir(parents=True,exist_ok=True)
    rows=r.pop("rows");r["case_files"]=[]
    for i in range(0,len(rows),32):
        path=a.out/f"cases-{i//32:02d}.jsonl";path.write_text("".join(json.dumps(x,separators=(",",":"))+"\n" for x in rows[i:i+32]));r["case_files"].append(path.name)
    (a.out/"report.json").write_text(json.dumps(r,indent=2)+"\n")
    print(json.dumps({"metrics":r["metrics"],"controls":r["controls"]},indent=2))
