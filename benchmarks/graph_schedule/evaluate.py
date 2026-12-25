import json,platform,random,subprocess,sys,tempfile,time
from collections import deque
from pathlib import Path
from runtime import graph_schedule as r

def tasks(seed):
    rng=random.Random(seed)
    near=[True]*(18 if seed==6001 else 6)+[False]*(6 if seed==6001 else 18)
    rng.shuffle(near);jobs=[]
    for i,easy in enumerate(near):
        while True:
            a,b=rng.sample(range(400),2)
            h=r.dist(a,b)
            if not (2<=h<=5 if easy else h>=18):continue
            blocked={n for n in range(400) if rng.random()<.25}-{a,b}
            queue=deque([a]);seen={a}
            while queue and b not in seen:
                for n in r.neighbors(queue.popleft(),blocked):
                    if n not in seen:seen.add(n);queue.append(n)
            if b in seen:break
        jobs.append({"id":f"j{i:02}","team":"AB"[i%2],"start":a,"end":b,"blocked":sorted(blocked)})
    return jobs

def run(jobs,policy,faulted):
    with tempfile.TemporaryDirectory() as d:
        path=str(Path(d)/"db")
        start=time.perf_counter();r.initialize(path,jobs,policy);crash=None
        if faulted:
            p=subprocess.run([sys.executable,"-m","benchmarks.graph_schedule.evaluate","child",path],capture_output=True,text=True)
            if p.returncode!=91:raise RuntimeError(p.stderr)
            crash=json.loads(p.stdout);r.abandon_stopped(path,crash["seq"])
        while r.step(path,faulted) is not None:pass
        state=r.snapshot(path);elapsed=time.perf_counter()-start
    root=0;actual=0;releasecharges=[];teams={"A":0,"B":0};released={"A":0,"B":0}
    team={j["id"]:j["team"] for j in jobs};status={j[0]:j[5] for j in state["jobs"]}
    for seq,j,h,q,ch,s,u,oh,res,rot in state["permits"]:
        root+=ch;teams[team[j]]+=ch;actual+=u or (crash["actual"] if crash and seq==crash["seq"] else 0)
        if res is not None and s=="settled" and not rot and status[j]=="released":
            releasecharges.append(root);released[team[j]]+=1
    return {"policy":policy,"faulted":faulted,"state":state,"crash":crash,
            "summary":{"released":sum(released.values()),"team_released":released,"team_charge":teams,
                       "charged":root,"actual":actual,"permits":len(state["permits"]),
                       "revoked":sum(s=="revoked" for s in status.values()),"open":sum(s=="open" for s in status.values()),
                       "release_charges":releasecharges,"elapsed":elapsed}}

def main(dest):
    report={"python":sys.version,"platform":platform.platform(),"cases":[]}
    for seed in (6001,6002):
        jobs=tasks(seed)
        for faulted in (False,True):
            for policy in r.SCHEDULES:
                c=run(jobs,policy,faulted);c["seed"]=seed;report["cases"].append(c)
                print(seed,faulted,policy,c["summary"],flush=True)
    Path(dest).write_text(json.dumps(report,separators=(",",":"))+"\n")
if __name__=="__main__":
    if sys.argv[1]=="child":r.step(sys.argv[2],True,True)
    else:main(sys.argv[1])
