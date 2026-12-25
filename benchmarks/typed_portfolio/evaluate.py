import json,random,sys,tempfile,time
from dataclasses import asdict
from pathlib import Path
from runtime import typed_portfolio as rt

def fixtures(seed,easy_count):
    rng=random.Random(seed)
    tasks=[]
    for k in range(12):
        for kind_index,kind in enumerate(("path","subset","memory")):
            n=k*3+kind_index; easy=k<easy_count
            if kind=="path":
                start,end=rng.sample(range(15),2)
                nodes=rng.sample([v for v in range(15) if v not in (start,end)],3)
                a,b,c=nodes
                edges=[[start,a],[a,b],[b,end],[c,a]]
                if easy: edges.append([start,end])
                rng.shuffle(edges)
                inp={"start":start,"end":end,"edges":edges}
            elif kind=="subset":
                vals=rng.sample(range(11,49),6)
                inp={"values":vals,"target":vals[0] if easy else vals[1]+vals[2]}
                if not easy and inp["target"]==vals[0]: vals[0]=100
            else:
                e=[{"type":"set","id":"a","key":"k","value":rng.randrange(1000)},
                   {"type":"set","id":"b","key":"k","value":rng.randrange(1000)},
                   {"type":"set","id":"c","key":"other","value":rng.randrange(1000)}]
                if not easy: e.append({"type":"retract","target":"b"})
                inp={"events":e,"key":"k"}
            tasks.append(rt.Task(f"t{n:02}", "A" if n%2==0 else "B",kind,inp))
    # Shuffle easy/hard within each kind across task positions while keeping team/id schedule.
    shuffled=[]
    for kind in ("path","subset","memory"):
        block=[t for t in tasks if t.kind==kind]; rng.shuffle(block); shuffled.append(block)
    return [rt.Task(f"t{n:02}","A" if n%2==0 else "B",shuffled[n%3][n//3].kind,
                    shuffled[n%3][n//3].inputs) for n in range(36)]

def evaluate():
    start=time.perf_counter()
    results=[]
    for seed,easy in ((57,9),(58,3)):
        tasks=fixtures(seed,easy)
        for policy in ("receipt-only","exact","cascade"):
            with tempfile.TemporaryDirectory() as d:
                path=str(Path(d)/"case.db")
                rt.setup(path,(120,70,70),tasks)
                cases=[]
                for n,t in enumerate(tasks):
                    stage="exact" if policy=="exact" else "cheap"
                    row={"task":asdict(t),"stages":[],"rotated":False}
                    while True:
                        work=rt.artifact(path,t,stage)
                        step={"stage":stage,"artifact":work}
                        row["stages"].append(step)
                        if work["state"]=="held":break
                        if n%6==0 and not row["rotated"]:
                            rt.rotate(path,t);row["rotated"]=True
                        decision=rt.release(path,t,stage,policy!="receipt-only")
                        step["decision"]=decision
                        if decision["state"]=="released":
                            row["replay"]=rt.release(path,t,stage,policy!="receipt-only")
                        if policy=="cascade" and stage=="cheap" and decision["state"]=="invalid":
                            stage="exact";continue
                        break
                    cases.append(row)
                results.append({"seed":seed,"policy":policy,"cases":cases,"snapshot":rt.snapshot(path)})
    return {"elapsed_seconds":time.perf_counter()-start,"results":results}

if __name__=="__main__":
    Path(sys.argv[1]).write_text(json.dumps(evaluate(),sort_keys=True,separators=(",",":"))+"\n")
