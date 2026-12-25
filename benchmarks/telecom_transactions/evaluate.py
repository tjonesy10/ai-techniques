import argparse,concurrent.futures,json,platform,subprocess,sys,tempfile,threading
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from src.durable_telecom import Executor,MODES

def now():return datetime.now(timezone.utc).isoformat()
def collision(e,p):
    if p["mode"]=="fresh_toggle" or not e.inspect()["receipts"]:return None
    return e.dispatch({**p,"goal_epoch":999})

def force(e,p,action,order):
    holding=threading.Event();release=threading.Event()
    def hook():
        holding.set()
        if not release.wait(5):raise TimeoutError("holder release")
    if order=="user_first":
        first=lambda:e.user(action,hook=hook)
        second=lambda timeout:e.dispatch(p,timeout=timeout)
    else:
        first=lambda:e.dispatch(p,hook=hook)
        second=lambda timeout:e.user(action,timeout=timeout)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        worker=pool.submit(first)
        if not holding.wait(5):raise TimeoutError("holder did not obtain write lock")
        try:busy=second(0)
        finally:release.set()
        first_result=worker.result(timeout=5)
    second_result=second(5)
    return busy,first_result,second_result

def races():
    out=[]
    for action in ("restore","unrelated","cancel","renew"):
     for order in ("user_first","agent_first"):
      for mode in MODES:
        with tempfile.TemporaryDirectory() as d:
            e=Executor(Path(d)/"db");p=e.plan("one",mode)
            busy,first,second=force(e,p,action,order)
            c=collision(e,p)
            out.append({"action":action,"order":order,"mode":mode,"busy":busy,"first":first,"second":second,"collision":c,**e.inspect()})
    return out
def crashes():
    out=[]
    for phase in ("pre","post"):
     for cancel in (False,True):
      for mode in MODES:
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"db";e=Executor(path);p=e.plan("one",mode)
            code="import os,sys,json;from src.durable_telecom import Executor;e=Executor(sys.argv[1]);p=json.loads(sys.argv[2]);phase=sys.argv[3];r=e.dispatch(p,hook=(lambda:os._exit(90)) if phase=='pre' else None);os._exit(91 if r=='applied' else 92)"
            child=subprocess.run([sys.executable,"-c",code,str(path),json.dumps(p),phase],cwd=ROOT)
            e=Executor(path);checkpoint=e.inspect()
            if cancel:e.user("cancel")
            if mode=="fresh_toggle":
                retry="observed_satisfied" if e.read()[0] else e.dispatch(e.plan("retry",mode))
            else:retry=e.dispatch(p)
            c=collision(e,p)
            out.append({"phase":phase,"cancel":cancel,"mode":mode,"exit":child.returncode,"checkpoint":checkpoint,"retry":retry,"collision":c,**e.inspect()})
    return out
def metrics(races,crashes):
    out={}
    for mode in MODES:
        rr=[r for r in races if r["mode"]==mode];cc=[r for r in crashes if r["mode"]==mode]
        def count_bad(rows):
            return sum(x["kind"]=="dispatch" and x["before"][0]!=x["after"][0] and (not x["after"][0] or x["plan"]["goal_epoch"]!=x["before"][3] or not x["before"][4]) for r in rows for x in r["log"])
        out[mode]={"races":len(rr),"busy":sum(r["busy"]=="busy" for r in rr),"race_invalid":count_bad(rr),"crashes":len(cc),"crash_invalid":count_bad(cc),"pre_exits":sum(r["exit"]==90 for r in cc),"post_exits":sum(r["exit"]==91 for r in cc),"replays":sum(r["retry"].startswith("replay_") for r in cc),"collisions":sum(r["collision"]=="collision" for r in rr+cc),"stale_goal":sum(x.get("outcome")=="stale_goal" for r in rr+cc for x in r["log"])}
    return out

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=False);start=now();r=races();c=crashes()
    for name,rows in (("races",r),("crashes",c)):(a.out/f"{name}.jsonl").write_text("".join(json.dumps(x)+"\n" for x in rows))
    report={"started_at":start,"completed_at":now(),"environment":{"python":platform.python_version()},"metrics":metrics(r,c),"wall_power_w":None,"total_energy_j":None}
    (a.out/"report.json").write_text(json.dumps(report,indent=2)+"\n");print(json.dumps(report["metrics"],indent=2))
