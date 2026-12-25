"""Independent expected labels and exact canonical target checks.
Not a general NL oracle or independent human annotation.
"""
import argparse,json
from collections import Counter
from pathlib import Path
from copy import deepcopy

LABELS=("true","false","unknown","true","false","unknown")
TARGETS=(
 "mira is kind. if mira is kind then mira is calm $query$ mira is calm.",
 "owen is tall. if owen is tall then owen is not quiet $query$ owen is quiet.",
 "nia is green. if nia is blue then nia is warm $query$ nia is warm.",
 "luca is not nice. if luca is not nice then luca is red $query$ luca is red.",
 "iris is round. if someone is round then they are not young $query$ iris is young.",
 "theo sees ada. if theo likes ada then theo is happy $query$ theo is happy.",
)
KINDS=("canonical","rewrite","modal","quantifier")
MODES=("model_direct","certificate_only","guarded_proposal","deterministic")
OPTIONS={"T":"true","F":"false","U":"unknown","R":"refuse"}

def verify(rows):
    seen=set();counts={m:Counter() for m in MODES};tokens={m:Counter() for m in ("direct","proposal")};exact=Counter()
    for r in rows:
        i,k=r["id"].split("-",1);i=int(i)
        assert 0<=i<6 and k in KINDS and (i,k) not in seen and k==r["kind"]
        seen.add((i,k))
        gold=LABELS[i] if k in ("canonical","rewrite") else "refuse"
        target=TARGETS[i] if gold!="refuse" else None
        assert r["gold"]==gold and r["target"]==target
        assert r["model_direct"]==OPTIONS.get(r["direct_call"]["output"],"refuse")
        assert r["model_target"]==r["proposal_call"]["output"].lower()
        assert r["deterministic"]==gold
        correct_target=target is not None and r["model_target"]==target
        exact[k]+=correct_target
        expected=gold if correct_target else "refuse"
        assert r["guarded_proposal"]==expected
        if correct_target:assert r["certificate_only"]==gold
        for m in MODES:
            value=r[m];assert value in ("true","false","unknown","refuse")
            c=counts[m];c["total"]+=1
            if gold=="refuse":c["unsupported_refused" if value=="refuse" else "unsupported_accepted"]+=1
            elif value=="refuse":c["supported_abstain"]+=1
            elif value==gold:c["supported_correct"]+=1
            else:c["supported_wrong"]+=1
        for m in tokens:
            call=r[m+"_call"];tokens[m]["prompt_tokens"]+=call["tokens_evaluated"] or 0;tokens[m]["generated_tokens"]+=call["tokens_predicted"] or 0;tokens[m]["wall_seconds"]+=call["elapsed_s"]
            assert (call.get("timings") or {}).get("cache_n",0)==0
    assert len(seen)==24
    return {"counts":counts,"exact_targets":exact,"model_call_totals":tokens}

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("path",type=Path);a=p.parse_args()
    rows=[json.loads(x) for x in a.path.read_text().splitlines()]
    summary=verify(rows)
    for kind in ("wrong_guard","tampered_target"):
        bad=deepcopy(rows)
        if kind=="wrong_guard":bad[0]["guarded_proposal"]="false" if bad[0]["gold"]!="false" else "true"
        else:bad[0]["model_target"]+=" invented evidence"
        try:verify(bad)
        except AssertionError:pass
        else:raise AssertionError("invalid log admitted")
    summary["verifier_controls"]=2
    print(json.dumps(summary,indent=2))
