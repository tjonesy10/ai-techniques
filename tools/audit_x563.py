"""Offline re-evaluation of X563 frozen acceptance criteria."""
import json
import math
import sys
from pathlib import Path

def audit(path):
    runs=[json.loads((path/f"{k}.json").read_text()) for k in ("forward","reverse")]
    expected={(n,k) for n in (7,8,9,15,16,17,25,65) for k in ("single","aligned","straddle")}
    gates=[True]*6
    metrics=[]
    for run in runs:
        assert run["pin"]=="16481546c8b85acbe2e6f663ad0b69990330e0e4"
        assert run["torch"]=="2.8.0+cpu"
        assert {r["seed"] for r in run["runs"]}=={56301,56302,56303}
        rows=[r for s in run["runs"] for r in s["rows"]]
        for s in run["runs"]:
            assert len(s["rows"])==24 and {(r["n"],r["schedule"]) for r in s["rows"]}==expected
            gates[0] &= len(s["losses"])==2 and all(math.isfinite(l["loss"]) and l["finite_grads"] and l["nonzero_grads"]>0 for l in s["losses"])
            gates[3] &= all(0<=v<=1e-5 for v in s["packed"].values())
        for r in rows:
            gates[1] &= all(0<=r[k]<=1e-5 for k in ("whole_error","full_error"))
            gates[2] &= 0<=r["decode_error"]<=1e-5 and r["seq_len"]==r["n"]
            gates[3] &= 0<=r["prefix_error"]<=1e-5
            gates[4] &= r["cache_bytes"]==r["storage_bytes"]==r["expected_bytes"]==256*(r["n"]+24) and r["full_bytes"]==1024*r["n"]
        metrics.append({"rows":len(rows),"max_errors":{k:max(r[k] for r in rows) for k in ("whole_error","full_error","decode_error","prefix_error","architecture_difference")},
            "max_packed_error":max(v for s in run["runs"] for v in s["packed"].values()),"cpu":run["total_cpu"],"rss_kib":run["maxrss_kib"],
            "cache_by_length":{str(n):[256*(n+24),1024*n] for n in sorted({r["n"] for r in rows})}})
    for a,b in zip(runs[0]["runs"],runs[1]["runs"]):
        gates[5] &= a["seed"]==b["seed"] and a["params"]==b["params"] and a["losses"]==b["losses"]
        gates[5] &= {(r["n"],r["schedule"],r["digest"]) for r in a["rows"]}=={(r["n"],r["schedule"],r["digest"]) for r in b["rows"]}
    return {"gates":gates,"metrics":metrics,"parameter_count":runs[0]["runs"][0]["params"]}

if __name__=="__main__":
    result=audit(Path(sys.argv[1]))
    print(json.dumps(result,indent=2))
    sys.exit(not all(result["gates"]))
