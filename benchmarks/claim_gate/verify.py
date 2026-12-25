"""Independent fixed outcome matrix; no calls to the implementation under test."""
import argparse,json
from collections import Counter
from pathlib import Path

EXPECTED_LABELS=("true","false","unknown","true")
VALID={"clean","irrelevant_note","reissued"}
ADMIT={
 "certificate_only":VALID|{"invented_same_label","source_change","same_value_revision","aba","cancel","renew","pipeline","unsupported_current"},
 "source_checked":VALID|{"same_value_revision","aba","cancel","renew","pipeline"},
 "issued_checked":VALID,
}
CASES=VALID|{"invented_same_label","wrong_label","wrong_proof","source_change","same_value_revision","aba","cancel","renew","pipeline","unsupported_current","unknown_job"}

def verify(data):
    seen=set();counts={m:Counter() for m in ADMIT}
    for r in data["rows"]:
        i,m,case=r["base"],r["mode"],r["case"]
        assert (i,m,case) not in seen and 0<=i<4 and case in CASES
        seen.add((i,m,case))
        assert r["label"]==EXPECTED_LABELS[i]
        assert r["candidate_label"]==EXPECTED_LABELS[i] if case!="wrong_label" else r["candidate_label"]!=EXPECTED_LABELS[i]
        admit=case in ADMIT[m]
        assert r["outcome"]==("released" if admit else "blocked")
        assert r["effect_count"]==int(admit)
        assert r["visible"]==([["op",EXPECTED_LABELS[i]]] if admit and case not in {"cancel","pipeline"} else [])
        counts[m]["correct_release" if admit and case in VALID else "invalid_release" if admit else "blocked"]+=1
    assert len(seen)==4*len(ADMIT)*len(CASES)
    seen=set()
    for r in data["crashes"]:
        i,w=r["base"],r["when"]
        assert (i,w) not in seen and 0<=i<4 and w in ("before","after")
        seen.add((i,w))
        assert r["exit"]==(41 if w=="before" else 42)
        assert r["retry"]==("blocked" if w=="before" else "replay")
        assert r["mutated_retry"]==("blocked" if w=="before" else "collision")
        assert r["effects"]==int(w=="after") and r["visible"]==[]
    assert len(seen)==8
    return counts

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("path",type=Path);a=p.parse_args()
    data=json.loads(a.path.read_text());counts=verify(data)
    # Control: alter one reported release and one crash receipt; judge must reject both.
    from copy import deepcopy
    bad=deepcopy(data);bad["rows"][0]["effect_count"]=9
    bad2=deepcopy(data);bad2["crashes"][0]["retry"]="replay"
    for b in (bad,bad2):
        try:verify(b)
        except AssertionError:pass
        else:raise AssertionError("judge accepted tampering")
    print(json.dumps({"counts":counts,"crashes":len(data["crashes"]),"verifier_controls":2},indent=2))
