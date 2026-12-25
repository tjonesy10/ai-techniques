import argparse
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
from src.ambiguous_work import Journal,work
from endpoint import Endpoint
from fixtures import cases,expected

MODES=("blind","assume","hold","reconcile")
def run():
    rows=[]
    for case in cases():
        for mode in MODES:
            with tempfile.TemporaryDirectory() as folder:
                jpath=Path(folder)/"intent.db"
                epath=Path(folder)/"endpoint.db"
                op,payload=case["operation"],case["payload"]
                j=Journal(jpath)
                endpoint=Endpoint(epath,lookup_kind=case["lookup"])
                if case["crash"]:
                    child=subprocess.run([sys.executable,"-c",
                        "import sys; from src.ambiguous_work import Journal,work; "
                        "from benchmarks.ambiguity.endpoint import Endpoint; "
                        "e=Endpoint(sys.argv[2],sys.argv[3]); "
                        "work(Journal(sys.argv[1]),sys.argv[4],sys.argv[5],e.send,e.lookup,sys.argv[6])",
                        str(jpath),str(epath),case["crash"],op,payload,mode],cwd=ROOT)
                    exit_code=child.returncode
                    pre_state=j.state(op)
                    state=work(j,op,payload,endpoint.send,endpoint.lookup,mode)
                else:
                    exit_code=None
                    pre_state=None
                    state=work(j,op,payload,endpoint.send,endpoint.lookup,mode)
                actual=endpoint.count()
                retry=work(j,op,payload,endpoint.send,endpoint.lookup,mode)
                want,want_count=expected(case,mode)
                passed=(state==want and actual==want_count and retry==want and endpoint.count()==want_count
                       and (exit_code==91 and pre_state=="pending" if case["crash"] else exit_code is None))
                rows.append({**case,"mode":mode,"state":state,"effects":actual,"retry":retry,
                             "exit":exit_code,"pre_state":pre_state,"passed":passed})
    return rows

def summary(rows):
    return {mode:{"total":len(m:=[r for r in rows if r["mode"]==mode]),"passed":sum(r["passed"] for r in m),
                  "correct_completion":sum(r["state"]=="complete" and r["effects"]==1 for r in m),
                  "false_completion":sum(r["state"]=="complete" and r["effects"]==0 for r in m),
                  "duplicate":sum(r["effects"]>1 for r in m),
                  "waiting":sum(r["state"]=="wait" for r in m),
                  "crash_exits":sum(r["exit"]==91 for r in m)} for mode in MODES}

def main():
    p=argparse.ArgumentParser();p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    start=datetime.now(timezone.utc).isoformat()
    rows=run();metrics=summary(rows);a.out.parent.mkdir(parents=True,exist_ok=True)
    for seed in range(8):
        (a.out.parent/f"cases-{seed:02}.jsonl").write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows if r["seed"]==seed))
    files=["src/ambiguous_work.py","benchmarks/ambiguity/fixtures.py","benchmarks/ambiguity/endpoint.py","benchmarks/ambiguity/evaluate.py"]
    report={"started_at":start,"completed_at":datetime.now(timezone.utc).isoformat(),"metrics":metrics,
            "hashes":{p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in files},
            "environment":{"python":platform.python_version(),"platform":platform.platform()},
            "model":None,"wall_power_w":None,"total_energy_j":None,"split":"development"}
    a.out.write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(metrics,indent=2))
    return int(not all(r["passed"] for r in rows))
if __name__=="__main__":sys.exit(main())
