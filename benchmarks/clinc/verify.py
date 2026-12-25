"""Independent standard-library recount of archived indexed predictions."""
import argparse
import hashlib
import json
from pathlib import Path

def verify(data,run):
    with data.open("rb") as f:digest=hashlib.file_digest(f,"sha256").hexdigest()
    report=json.loads((run/"report.json").read_text())
    assert digest==report["dataset_sha256"]
    with (run/"calibration.json").open("rb") as f:
        assert hashlib.file_digest(f,"sha256").hexdigest()==report["calibration_sha256"]
    source=json.loads(data.read_text())
    gold=[row[1] for row in source["test"]+source["oos_test"]]
    labels=json.loads((run/"labels.json").read_text())
    assert len(labels)==151 and len(set(labels))==151
    cal=json.loads((run/"calibration.json").read_text())
    modes=("word","wordchar")
    policies=("always","score","score_gap")
    totals={m:{p:dict(known_n=0,oos_n=0,known_accepted=0,known_correct=0,known_wrong=0,known_rejected=0,oos_accepted=0,oos_rejected=0) for p in policies} for m in modes}
    seen=set()
    near_boundary=0
    for file in sorted(run.glob("predictions-*.jsonl")):
        for line in file.read_text().splitlines():
            row=json.loads(line)
            assert len(row)==12
            i,idx,*rest=row
            assert 0<=i<len(gold) and i not in seen and 0<=idx<len(labels) and labels[idx]==gold[i]
            seen.add(i)
            for j,mode in enumerate(modes):
                pred,score,gap,one,two=rest[j*5:j*5+5]
                assert 0<=pred<len(labels) and labels[pred]!="oos" and one in (0,1) and two in (0,1)
                for policy,accepted in zip(policies,(1,one,two)):
                    if policy!="always":
                        th=cal["models"][mode][policy]["threshold"]
                        if min(abs(score-th["score"]),abs(gap-th["gap"]))<=1e-8:
                            near_boundary+=1
                        else:assert bool(accepted)==(score>=th["score"] and gap>=th["gap"])
                    t=totals[mode][policy]
                    if gold[i]=="oos":
                        t["oos_n"]+=1;t["oos_accepted" if accepted else "oos_rejected"]+=1
                    else:
                        t["known_n"]+=1
                        if accepted:
                            t["known_accepted"]+=1;t["known_correct" if labels[pred]==gold[i] else "known_wrong"]+=1
                        else:t["known_rejected"]+=1
    assert seen==set(range(len(gold))) and len(gold)==5500
    for mode in modes:
        for policy in policies:
            t=totals[mode][policy]
            for k,v in t.items():assert v==report["models"][mode][policy][k],(mode,policy,k,v)
    return {"indexed_rows":len(seen),"label_count":len(labels),"model_policy_count":6,"all_integer_metrics_match":True,
            "rounded_near_boundary_checks":near_boundary,"integer_counts":totals}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--run",type=Path,required=True);a=p.parse_args()
    print(json.dumps(verify(a.data,a.run),indent=2))
