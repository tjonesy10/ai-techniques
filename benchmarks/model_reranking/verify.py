"""Recount labels independently against pinned data; reconstruct eligible selection.
Source model rankings and similarities are recorded, not independently retrained.
"""
import argparse
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import random

SHA="36923c3705a59e08fe9c3883d8bc2dd966ef93e22cb78ac41171782a698d56e0"
MODES=("abstain","svm","nearest","model","consensus")

def verify(rows,selection,data):
    assert selection["threshold"]==0.15279597322712674 and selection["seed"]==3701
    eligible=selection["rejected_indices"]
    assert sorted(set(eligible))==eligible and min(eligible)>=0 and max(eligible)<5500
    ids=[]
    for a,b in ((0,4500),(4500,5500)):
        candidates=[i for i in eligible if a<=i<b]
        random.Random(3701+a).shuffle(candidates);ids+=candidates[:24]
    assert ids==selection["sample"] and len(set(ids))==48
    expected=[x for p in zip(ids[:24],ids[24:]) for x in p]
    assert [r["index"] for r in rows]==expected
    test=data["test"]+data["oos_test"];train=data["train"]
    counts={m:Counter() for m in MODES};top3=Counter();t=Counter();pair=Counter()
    for r in rows:
        i=r["index"];gold=test[i][1]
        assert r["gold"]==gold and r["max_score"]<selection["threshold"]
        labels=r["top3"];assert len(set(labels))==3 and labels[0]==r["svm"] and "oos" not in labels
        opts=labels+["oos"];random.Random(3701+i).shuffle(opts)
        assert r["options"]==dict(zip("ABCD",opts))
        for label in labels:
            ex=r["examples"][label]
            assert len(set(ex))==2 and all(0<=j<len(train) and train[j][1]==label for j in ex)
        assert r["nearest"]==max(labels,key=lambda l:r["similarities"][l])
        assert r["model"]==r["options"].get(r["choice"],"oos")
        assert r["consensus"]==(r["model"] if r["model"]==r["svm"] else "oos")
        assert (r.get("timings") or {}).get("cache_n",0)==0
        if gold!="oos":
            top3["known_total"]+=1
            top3["known_in_top3"]+=gold in labels
        for m in MODES:
            pred="oos" if m=="abstain" else r[m]
            if gold=="oos":counts[m]["oos_refused" if pred=="oos" else "oos_wrong_proposed"]+=1
            elif pred=="oos":counts[m]["known_abstain"]+=1
            elif pred==gold:counts[m]["known_correct"]+=1
            else:counts[m]["known_wrong"]+=1
        if gold!="oos":
            pair["model_correct_svm_wrong"]+=(r["model"]==gold and r["svm"]!=gold)
            pair["svm_correct_model_wrong"]+=(r["svm"]==gold and r["model"]!=gold)
        t["prompt_tokens"]+=r["tokens_evaluated"] or 0;t["generated_tokens"]+=r["tokens_predicted"] or 0;t["wall_seconds"]+=r["wall_seconds"]
    return {"counts":counts,"top3":top3,"paired_known":pair,"model_call_totals":t,"pool_rejects":{"known":sum(i<4500 for i in eligible),"oos":sum(i>=4500 for i in eligible)}}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--run",type=Path,required=True);a=p.parse_args()
    assert sha256(a.data.read_bytes()).hexdigest()==SHA
    data=json.loads(a.data.read_text());rows=[json.loads(x) for x in (a.run/"cases.jsonl").read_text().splitlines()]
    selection=json.loads((a.run/"selection.json").read_text());result=verify(rows,selection,data)
    for kind in ("gold","choice","sample"):
        bad=deepcopy(rows);s=deepcopy(selection)
        if kind=="gold":bad[0]["gold"]="tampered"
        elif kind=="choice":bad[0]["model"]="tampered"
        else:s["sample"][0]=s["sample"][1]
        try:verify(bad,s,data)
        except AssertionError:pass
        else:raise AssertionError("tampered run admitted")
    result["verifier_controls"]=3
    print(json.dumps(result,indent=2))
