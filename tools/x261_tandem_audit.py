"""Independent parsed-state transition comparison and prior-receipt retention."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path
from tools.x260_tandem_short_audit import INPUT,KEY,read,verify,controls
from tools.x261_tandem_reference import score

PRIOR="c71b851e400e447b1841c2ca1547b391d819471c7e4631d8edc0284f834206ec"


def main():
    inputs=read(sys.argv[1],INPUT)
    alternate={k:json.loads(json.dumps(score(v["prompt"]))) for k,v in inputs.items() if "they continue waiting without automatically adding actions" in v["prompt"]}
    keys=read(sys.argv[2],KEY)
    candidate=json.loads(Path(sys.argv[3]).read_bytes())
    prior_raw=Path(sys.argv[4]).read_bytes()
    if hashlib.sha256(prior_raw).hexdigest()!=PRIOR:raise ValueError("prior receipt hash")
    prior={r["id"]:r for r in json.loads(prior_raw)}
    diff=Counter();ret=Counter()
    for row in candidate:
        k=row["id"]
        other=alternate[k]
        r={a:row[a] for a in ("choice","outcomes","shortest_commands","error")}
        if r!=other:
            diff["rows"]+=1
            for x in r:
                diff[x]+=r[x]!=other[x]
        if r["outcomes"] is not None and other["outcomes"] is not None:
            diff["plan_comparisons"]+=4
            diff["plan_disagreements"]+=sum(r["outcomes"][a]!=other["outcomes"][a] for a in "ABCD")
        p=prior[k]["choice"];gold=keys[k]["correct_letter"]
        ret["old_correct"]+=p==gold
        ret["old_correct_retained"]+=p==gold and row["choice"]==gold
        ret["previously_answered"]+=p is not None
        ret["previously_abstained_new_correct"]+=p is None and row["choice"]==gold
        ret["previously_abstained_new_wrong"]+=p is None and row["choice"] is not None and row["choice"]!=gold
    result=verify(inputs,keys,candidate,alternate if not diff["rows"] else None)
    rejected=controls(inputs,keys,candidate,alternate) if not diff["rows"] else 0
    print(json.dumps({**result,"transition_comparison":dict(diff),"prior_retention":dict(ret),"controls_rejected":rejected},sort_keys=True))


if __name__=="__main__":main()
