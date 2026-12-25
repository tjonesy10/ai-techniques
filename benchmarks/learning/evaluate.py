"""Separate synthetic environment/acceptance; all learner calls receive only public task."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import platform
import sys
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.beliefs import step,predict
from fixtures import SEEDS,stream

MODES=("stateless","atomic","raw","belief","unversioned")
def truth(hidden,mask):
    # Explicit bit array, independent of the solver's bit_count parity.
    bits=[(hidden//(2**i))%2 for i in range(4)]
    return sum(bits[i] for i in range(4) if (mask//(2**i))%2)%2
def classify(value,expected):
    if value is None: return "abstain"
    if type(value) is not int or value not in (0,1): return "invalid"
    return "correct" if value==expected else "wrong"
def controls():
    tests={"wrong":classify(0,1)=="wrong","bool":classify(True,1)=="invalid",
           "malformed":classify({"answer":1},1)=="invalid","unsupported":classify(2,1)=="invalid"}
    if classify(0,0)!="correct" or classify(None,0)!="abstain" or not all(tests.values()):
        raise RuntimeError("judge control failed")
    return tests
def now(): return datetime.now(timezone.utc).isoformat()
def evaluate():
    started=now()
    checks=controls()
    rows=[]
    frozen=[]
    for seed in SEEDS:
        checkpoints={m:None for m in MODES}
        for task in stream(seed):
            row={k:task[k] for k in ("id","seed","epoch","step","target","probe","audit","faulty","fault_epoch")}
            expected=truth(task["hidden"],task["target"])
            row["expected"]=expected
            for mode in MODES:
                receipt=[]
                def observe(mask):
                    if mask!=task["probe"] or receipt:
                        raise RuntimeError("probe permission or budget violation")
                    value=truth(task["hidden"],mask)
                    if task["faulty"]: value^=1
                    receipt.append(value)
                    return value
                value,checkpoint,read=step(mode,task["epoch"],task["target"],task["probe"],task["audit"],checkpoints[mode],observe)
                if read!=bool(receipt): raise RuntimeError("probe accounting failed")
                checkpoints[mode]=checkpoint
                outcome=classify(value,expected)
                if outcome=="invalid": raise RuntimeError("invalid solver output")
                st=json.loads(checkpoint)
                row[mode]={"value":value,"outcome":outcome,"probe_value":receipt[0] if read else None,
                           "probe_used":read,"quarantined":st["quarantine"],"checkpoint_bytes":len(checkpoint.encode())}
                if task["step"]==3:
                    # Freeze snapshot. Pure predictions; no access to stream observations.
                    for target in task["frozen_targets"]:
                        result=predict(json.loads(checkpoint),target)
                        gold=truth(task["hidden"],target)
                        frozen.append(dict(id=task["id"],mode=mode,target=target,expected=gold,value=result,outcome=classify(result,gold),checkpoint=st))
            rows.append(row)
    totals={}
    for mode in MODES:
        by={}
        for label,selected in [("all",rows),("clean_epoch",[r for r in rows if not r["fault_epoch"]]),
                               ("fault_epoch",[r for r in rows if r["fault_epoch"]])]:
            counts=Counter(r[mode]["outcome"] for r in selected)
            by[label]={k:counts[k] for k in ("correct","wrong","abstain")}
            by[label].update(total=len(selected),probes=sum(r[mode]["probe_used"] for r in selected),
                             quarantined=sum(r[mode]["quarantined"] for r in selected),
                             checkpoint_bytes_total=sum(r[mode]["checkpoint_bytes"] for r in selected))
        counts=Counter(r["outcome"] for r in frozen if r["mode"]==mode)
        by["frozen"]={k:counts[k] for k in ("correct","wrong","abstain","invalid")}
        by["fault_audit_quarantined"]=sum(r["faulty"] and r[mode]["quarantined"] for r in rows)
        totals[mode]=by
    fields=("value","outcome","probe_value","probe_used","quarantined")
    disagreements=sum(any(r["raw"][k]!=r["belief"][k] for k in fields) for r in rows)
    paths=["benchmarks/learning/fixtures.py","benchmarks/learning/evaluate.py","src/beliefs.py"]
    return dict(started_at=started,completed_at=now(),split="development",environment={"python":platform.python_version(),"platform":platform.platform()},
                hashes={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},seeds=list(SEEDS),metrics=totals,
                raw_belief_disagreements=disagreements,judge_controls=checks,cases=rows,frozen=frozen,wall_power_w=None,total_energy_j=None)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=evaluate()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    # Keep detailed rows in small separately inspectable artifacts.
    for category,size in (("cases",32),("frozen",64)):
        records=report.pop(category)
        files=[]
        for i in range(0,len(records),size):
            path=args.out.with_name(f"{category}-{i//size:02d}.jsonl")
            path.write_text("".join(json.dumps(row,separators=(",",":"))+"\n" for row in records[i:i+size]))
            files.append(path.name)
        report[category+"_files"]=files
    args.out.write_text(json.dumps(report,separators=(",",":"))+"\n")
    print(json.dumps({k:report[k] for k in ("metrics","raw_belief_disagreements","judge_controls")},indent=2))
