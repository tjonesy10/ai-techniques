"""Public constructive retraction/retained-state comparison."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import importlib.util
import json
from pathlib import Path
import platform
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.retraction import chronological, coarse, sql_reference
from fixtures import cases

spec = importlib.util.spec_from_file_location("memory_judge", ROOT/"benchmarks/memory/evaluate.py")
judge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(judge)
def now():
    return datetime.now(timezone.utc).isoformat()

def evaluate():
    started = now()
    controls = {n: not judge.accepts(g,b) for n,g,b in judge.cheat_cases()}
    if not all(controls.values()):
        raise RuntimeError("judge negative control failed")
    records = []
    policies = {"chronological":chronological,"coarse":coarse,"sql_reference":sql_reference}
    for c in cases():
        row = {k:c[k] for k in ("id","template","expected")}
        for name, policy in policies.items():
            result = policy(c["events"], c["query"])
            row[name] = {"answer":result,"accepted":judge.accepts(c["expected"],result)}
        records.append(row)
    totals = {}
    for name in policies:
        failed = [r for r in records if not r[name]["accepted"]]
        totals[name] = {"accepted":len(records)-len(failed),"total":len(records),
                        "false_disclosures":sum(r["expected"]["status"] in ("denied","withheld") and
                        (r[name]["answer"]["value"] is not None or bool(r[name]["answer"]["evidence"])) for r in records),
                        "failures_by_template":dict(Counter(r["template"] for r in failed))}
    paths = ["benchmarks/retraction/fixtures.py","src/retraction.py","src/memory.py","benchmarks/retraction/evaluate.py","benchmarks/memory/evaluate.py"]
    return {"started_at":started,"completed_at":now(),"split":"development","seeds":list(range(8)),
            "environment":{"python":platform.python_version(),"platform":platform.platform()},
            "hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in paths},
            "metrics":totals,"judge_controls":controls,"coarse_sql_disagreements":sum(not judge.accepts(r["coarse"]["answer"],r["sql_reference"]["answer"]) for r in records),
            "cases":records,"wall_power_w":None,"total_energy_j":None}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    report=evaluate()
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(report,separators=(',',':'))+"\n")
    print(json.dumps({k:report[k] for k in ("metrics","judge_controls","coarse_sql_disagreements")},indent=2))
