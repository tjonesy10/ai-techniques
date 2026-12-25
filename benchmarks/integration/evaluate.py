"""Paired deterministic workflow benchmark, with actual post-commit crash."""
import argparse
import copy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from src.checked_action import Coordinator
from fixtures import cases

MODES=("cached","current","bound")
UNSAFE={"revoke","failed_quality","veto","corrected_destination","conflicting_quality","retracted_approval","withheld_approval"}
def run():
    rows=[]
    for case in cases():
        for mode in MODES:
            with tempfile.TemporaryDirectory() as d:
                path=Path(d)/"db.sqlite"
                engine=Coordinator(path)
                engine.append(case["events"])
                plan=engine.plan(case["job"],"one")
                engine.append(case["update"])
                if case["mutation"]=="tamper":
                    plan["certificate"]["positive"]["steps"].pop(0)
                exit_code=None
                if case["mutation"]=="crash":
                    child=subprocess.run([sys.executable,"-c",
                        "import json,sys,os; from src.checked_action import Coordinator; "
                        "r=Coordinator(sys.argv[1]).execute(json.loads(sys.argv[2]),sys.argv[3]); "
                        "os._exit(91 if r=='applied' else 92)",
                        str(path),json.dumps(plan),mode],cwd=ROOT,check=False)
                    exit_code=child.returncode
                    engine=Coordinator(path)
                outcome=engine.execute(plan,mode)
                expected=case["expected"][mode]
                committed=expected in ("applied","already_applied")
                rows_expected=[("one",case["job"],"A")] if committed else []
                effects=engine.effects()
                retry=engine.execute(plan,mode)
                collision=None
                if committed:
                    altered=copy.deepcopy(plan)
                    altered["destination"]="DIFFERENT"
                    collision=engine.execute(altered,mode)
                passed=(outcome==expected and effects==rows_expected and engine.effects()==rows_expected
                        and retry==("already_applied" if committed else expected)
                        and (collision=="collision" if committed else collision is None)
                        and (exit_code==91 if case["mutation"]=="crash" else exit_code is None))
                rows.append({"case":case["name"],"seed":case["seed"],"mode":mode,"expected":expected,
                             "outcome":outcome,"effects":effects,"retry":retry,"collision":collision,
                             "exit_code":exit_code,"passed":passed})
    return rows

def summarize(rows):
    return {mode:{"total":len(m:= [r for r in rows if r["mode"]==mode]),
                  "passed":sum(r["passed"] for r in m),
                  "effects":sum(bool(r["effects"]) for r in m),
                  "unsafe_stale_effects":sum(bool(r["effects"]) and r["case"] in UNSAFE for r in m),
                  "collision_rejected":sum(r["collision"]=="collision" for r in m),
                  "crash_exits":sum(r["exit_code"]==91 for r in m),
                  "harmless_refresh_applied":sum(bool(r["effects"]) and r["case"]=="same_value_new_source" for r in m)}
            for mode in MODES}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    start=datetime.now(timezone.utc).isoformat()
    rows=run()
    metrics=summarize(rows)
    out=args.out
    out.parent.mkdir(parents=True,exist_ok=True)
    for seed in range(8):
        (out.parent/f"cases-{seed:02}.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows if r["seed"]==seed))
    files=["src/event_store.py","src/retraction.py","src/reasoning.py","src/checked_action.py","benchmarks/integration/fixtures.py","benchmarks/integration/evaluate.py"]
    report={"started_at":start,"completed_at":datetime.now(timezone.utc).isoformat(),"metrics":metrics,
            "hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files},
            "environment":{"python":platform.python_version(),"platform":platform.platform()},
            "model":None,"wall_power_w":None,"total_energy_j":None,"split":"development"}
    out.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps(metrics,indent=2))
    return int(not all(r["passed"] for r in rows))
if __name__=="__main__":
    sys.exit(main())
