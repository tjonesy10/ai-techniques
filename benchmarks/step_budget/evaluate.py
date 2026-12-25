"""Run registered X59 under a bounded local workload."""
import json,random,subprocess,sys,tempfile,time,platform
from pathlib import Path
from runtime.step_budget import initialize,step,abandon_stopped,snapshot,POLICIES

def tasks(seed):
    rng=random.Random(seed)
    easy=[True]*(18 if seed==5901 else 6)+[False]*(6 if seed==5901 else 18)
    rng.shuffle(easy)
    out=[]
    for i,reachable in enumerate(easy):
        weights=[2*rng.randint(1,20) for _ in range(10)]
        mask=rng.randrange(1,1024)
        target=sum(w for k,w in enumerate(weights) if mask & (1<<k)) if reachable else 2*rng.randint(1,100)+1
        out.append({"id":f"j{i:02}","team":"AB"[i%2],"weights":weights,"target":target})
    return out

def run(jobs,policy,faulted):
    with tempfile.TemporaryDirectory() as d:
        path=str(Path(d)/"state.db")
        started=time.perf_counter()
        initialize(path,jobs)
        faults=["reserve","compute"] if faulted else []
        crashes=[]
        for j in jobs:
            while True:
                if faults:
                    # Only these known first attempts might deliberately exit.
                    p=subprocess.run([sys.executable,"-m","benchmarks.step_budget.evaluate","worker",path,j["id"],policy,faults[0]],capture_output=True,text=True)
                    if p.returncode==91:
                        crashes.append(json.loads(p.stdout));faults.pop(0)
                        abandon_stopped(path,j["id"]);continue
                    if p.returncode!=0:raise RuntimeError(p.stderr)
                    if p.stdout.strip()!="null":raise ValueError(p.stdout)
                    break
                outcome=step(path,j["id"],policy)
                if outcome is None or outcome[1] is not None:break
        state=snapshot(path)
        elapsed=time.perf_counter()-started
        if faults:raise RuntimeError("fault not reached")
        actual={x["seq"]:x["actual"] for x in crashes}
        charges={"A":0,"B":0}
        performed={"A":0,"B":0}
        team={j["id"]:j["team"] for j in jobs}
        for seq,j,start,q,charge,status,used,result in state["permits"]:
            charges[team[j]]+=charge
            performed[team[j]]+=actual.get(seq,used or 0)
        return {"policy":policy,"faulted":faulted,"state":state,"crashes":crashes,
                "summary":{"completed":sum(j[-1] is not None for j in state["jobs"]),
                "witnesses":sum(j[-1] not in (None,"unsat") for j in state["jobs"]),
                "unsat":sum(j[-1]=="unsat" for j in state["jobs"]),
                "charged":sum(charges.values()),"actual":sum(performed.values()),"team_charge":charges,
                "team_actual":performed,"permits":len(state["permits"]),"elapsed":elapsed}}

def main(dest):
    report={"python":sys.version,"platform":platform.platform(),"cases":[]}
    for seed in (5901,5902):
        jobs=tasks(seed)
        for faulted in (False,True):
            for policy in POLICIES:
                case=run(jobs,policy,faulted)
                case["seed"]=seed
                report["cases"].append(case)
    Path(dest).write_text(json.dumps(report,separators=(",",":"))+"\n")
    for c in report["cases"]:print(c["seed"],c["faulted"],c["policy"],c["summary"])

if __name__=="__main__":
    if sys.argv[1]=="worker":print(json.dumps(step(*sys.argv[2:])))
    else:main(sys.argv[1])
