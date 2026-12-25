"""Independent recount from encoded test predictions; no classifier needed."""
import argparse
import base64
import gzip
import hashlib
import json
from pathlib import Path

def verify(data,domains,run):
    report=json.loads((run/"report.json").read_text())
    for path,key in [(data,"dataset_sha256"),(domains,"domains_sha256")]:
        with path.open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==report[key]
    gold=[r[1] for r in json.loads(data.read_text())["test"]]
    dmap=json.loads(domains.read_text())
    labels=json.loads((run/"labels.json").read_text())
    assert len(labels)==len(set(labels))==150
    seen_total=0;all_stages=0;disagreements=0
    for schedule,order in (("ascending",sorted(dmap)),("descending",sorted(dmap,reverse=True))):
        seen=set()
        for stage,domain in enumerate(order,1):
            r=json.loads((run/f"{schedule}-{stage:02}.json").read_text())
            assert r["domain"]==domain and r["stage"]==stage
            current=set(dmap[domain]);seen.update(current)
            idx,expected,preds=json.loads(gzip.decompress(base64.b64decode(r["predictions"])))
            assert idx==[i for i,g in enumerate(gold) if g in seen]
            assert [labels[j] for j in expected]==[gold[i] for i in idx]
            for m,p in preds.items():
                assert len(p)==len(idx) and all(0<=v<len(labels) for v in p)
                prior_n=sum(gold[i] not in current for i in idx)
                prior_correct=sum(gold[i] not in current and labels[v]==gold[i] for i,v in zip(idx,p))
                curr_correct=sum(gold[i] in current and labels[v]==gold[i] for i,v in zip(idx,p))
                counted={"seen_n":len(idx),"seen_correct":prior_correct+curr_correct,"prior_n":prior_n,"prior_correct":prior_correct,
                         "current_n":len(idx)-prior_n,"current_correct":curr_correct}
                assert counted==r["metrics"][m]
                summary=next(s for s in report["stages"] if s["schedule"]==schedule and s["stage"]==stage)
                assert counted==summary["metrics"][m]
            diff=sum(a!=b for a,b in zip(preds["stats"],preds["replay"]))
            assert diff==r["prediction_tie_disagreements"]
            disagreements+=diff
            seen_total+=len(idx);all_stages+=1
    a=(run/"ascending-final-checkpoint.sha256").read_text().strip()
    b=(run/"descending-final-checkpoint.sha256").read_text().strip()
    assert a==b and len(a)==64
    assert all_stages==20 and seen_total==49500
    return {"stages":all_stages,"indexed_seen_predictions_per_method":seen_total,"prediction_disagreements":disagreements,
            "complete_recount":True,"final_checkpoint_order_invariant":True,"final_checkpoint_sha256":a}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--domains",type=Path,required=True);p.add_argument("--run",type=Path,required=True);a=p.parse_args()
    print(json.dumps(verify(a.data,a.domains,a.run),indent=2))
