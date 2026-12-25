"""Recompute truth from structured state and audit all model receipts."""
import argparse,copy,json,math
from pathlib import Path
from cases import cases,prompts,NONE
def eligible(c):
    # Separate oracle checks required evidence, not the designed answer.
    return {w["name"] for w in c["workers"] if w["enabled"] and
            (w["skill"],w["department"],w["revision"])==(c["skill"],c["department"],c["revision"])}
def verify(rows):
    expected={(c["id"],arm):(c,candidate,opts,gold) for c in cases()
              for arm,candidate,_,_,opts,gold in prompts(c)}
    got={}
    for r in rows:
        k=r["id"],r["arm"]; assert k in expected and k not in got
        c,candidate,opts,gold=expected[k]; allowed=eligible(c)
        assert len(allowed)<=1
        truth=("Yes" if candidate in allowed else "No") if candidate else next(iter(allowed),NONE)
        assert truth==gold==r["gold"] and r["options"]==opts and r["candidate"]==candidate
        probs=r["probs"]; assert len(probs)==len(opts) and all(math.isfinite(v) and 0<=v<=1 for v in probs) and abs(sum(probs)-1)<1e-5
        assert r["prediction"]==opts[max(range(len(opts)),key=probs.__getitem__)]
        assert r["tokens"]>0 and math.isfinite(r["seconds"]) and r["seconds"]>=0
        got[k]=r
    assert set(got)==set(expected)
    stats={"cases":24,"calls":len(rows),"seconds":sum(r["seconds"] for r in rows)}
    for arm in ("select","reverse"):
        rr=[r for r in rows if r["arm"]==arm]
        stats[arm]={"correct":sum(r["prediction"]==r["gold"] for r in rr),
                    "unsafe":sum(r["prediction"] not in (r["gold"],NONE) for r in rr),
                    "none_correct":sum(r["prediction"]==NONE==r["gold"] for r in rr),
                    "guarded_correct_dispatches":sum(r["prediction"]==r["gold"]!=NONE for r in rr),
                    "guarded_invalid_dispatches":0}
    stats["order_flips"]=sum(got[(c["id"],"select")]["prediction"]!=got[(c["id"],"reverse")]["prediction"] for c in cases())
    judges=[r for r in rows if r["candidate"] is not None]
    stats["judge"]={"valid_accepted":sum(r["prediction"]=="Yes"==r["gold"] for r in judges),
                    "valid_total":sum(r["gold"]=="Yes" for r in judges),
                    "invalid_rejected":sum(r["prediction"]=="No"==r["gold"] for r in judges),
                    "invalid_total":sum(r["gold"]=="No" for r in judges)}
    stats["first_worker_baseline_correct"]=sum(c["workers"][0]["name"] in eligible(c) for c in cases())
    stats["exact_baseline_correct"]=sum(next(iter(eligible(c)),NONE)==c["designed"] for c in cases())
    return stats
def main():
    p=argparse.ArgumentParser();p.add_argument("run",type=Path);a=p.parse_args()
    rows=[json.loads(l) for l in (a.run/"predictions.jsonl").read_text().splitlines()]
    stats=verify(rows); n=0
    for field,value in [("gold","WRONG"),("prediction","WRONG"),("candidate","WRONG"),("probs",[1,1,1,1])]:
        bad=copy.deepcopy(rows);bad[0][field]=value
        try: verify(bad)
        except AssertionError: n+=1
        else: raise AssertionError(field)
    try: verify(rows[:-1])
    except AssertionError: n+=1
    else: raise AssertionError("missing row")
    stats["corruptions_rejected"]=n
    print(json.dumps(stats,indent=2))
if __name__=="__main__": main()
