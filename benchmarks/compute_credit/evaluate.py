"""Exercise local shared budget with real subprocess exits and thread races."""
import argparse,concurrent.futures,json,subprocess,sys,tempfile,threading,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from runtime.compute_credit import Job,initialize,submit,snapshot
POLICIES=("post","reserve","reconcile")
def metrics(s):
    jobs={j[0]:j for j in s["jobs"]};a={r[0]:r for r in s["attempts"]}
    by={k:{"charged":0,"started":0} for k in ("A","B")}
    for aid,j,c in s["attempts"]:by[jobs[j][1]]["charged"]+=c
    for aid,u,_ in s["workers"]:by[jobs[a[aid][1]][1]]["started"]+=u
    used=sum(x["started"] for x in by.values());charged=sum(x["charged"] for x in by.values())
    return {"charged":charged,"started":used,"by_team":by,"root_violation":used>s["limits"][0],"team_violation":any(by[t]["started"]>s["limits"][k] for k,t in [(1,"A"),(2,"B")]),"published":len(s["published"]),"attempts":len(a),"starts":len(s["workers"]),"duplicate_starts":len(s["workers"])-len({a[w[0]][1] for w in s["workers"]}),"stranded":charged-sum(a[w[0]][2] for w in s["workers"])}
def seq(path,caps,target,fault,policy):
    jobs=[Job(str(i),t,f"payload-{i}",2) for i,t in enumerate(("A","B","A","B"))];initialize(path,caps,jobs)
    events=[];exitcodes=[]
    for i,j in enumerate(jobs):
        if i==target:
            c=subprocess.run([sys.executable,__file__,"child",str(path),policy,str(i),fault],capture_output=True,text=True,timeout=8)
            exitcodes.append(c.returncode)
            if c.returncode!=91:raise RuntimeError(c.stderr+str(c.returncode))
            events.append({"job":j.id,"state":"crash","fault":fault,"exit":c.returncode})
        result=submit(path,j,policy)
        events.append({"job":j.id,**result})
    # A changed payload/units/team must not mutate any durable rows.
    rejected=0;snap=snapshot(path)
    for j in [Job("0","A","changed",2),Job("0","A","payload-0",3),Job("0","B","payload-0",2)]:
        try:submit(path,j,policy)
        except ValueError:rejected+=1
        else:raise RuntimeError("invalid binding accepted")
    assert rejected==3 and snapshot(path)==snap
    return {"kind":"seq","caps":caps,"target":target,"fault":fault,"policy":policy,"events":events,"exitcodes":exitcodes,"binding_rejections":rejected,"snapshot":snap,"metrics":metrics(snap)}
def race(path,caps,layout,rep,policy):
    jobs=[Job("0","A","race-0",3),Job("1","A" if layout=="same" else "B","race-1",3)]
    initialize(path,caps,jobs);barrier=threading.Barrier(2)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        futures=[pool.submit(submit,path,j,policy,None,barrier) for j in jobs]
        events=[{"job":j.id,**f.result(timeout=15)} for j,f in zip(jobs,futures)]
    snap=snapshot(path)
    return {"kind":"race","caps":caps,"layout":layout,"rep":rep,"policy":policy,"events":events,"snapshot":snap,"metrics":metrics(snap)}
def run(out):
    start=time.perf_counter();rows=[]
    with tempfile.TemporaryDirectory() as temp:
        p=Path(temp)
        for cap in [(6,4,4),(8,4,4)]:
            for target,fault in [(None,None)]+[(i,x) for i in (0,1) for x in ("reserved","computed","receipt","published")]:
                for policy in POLICIES:rows.append(seq(p/f"{len(rows)}.db",cap,target,fault,policy))
        for cap in [(4,3,3),(5,4,4)]:
            for layout in ("same","cross"):
                for rep in range(3):
                    for policy in POLICIES:rows.append(race(p/f"{len(rows)}.db",cap,layout,rep,policy))
    report={"rows":rows,"elapsed_seconds":time.perf_counter()-start}
    out.write_text(json.dumps(report,separators=(",",":"))+"\n")
if __name__=="__main__":
    if sys.argv[1]=="child":
        _,_,path,policy,i,fault=sys.argv
        submit(path,Job(i,"A" if i=="0" else "B","payload-"+i,2),policy,fault)
    else:run(Path(sys.argv[1]))
