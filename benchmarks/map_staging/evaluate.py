import json,time,sys
from pathlib import Path
from runtime.map_staging import Planner,POLICIES
from benchmarks.map_memory.evaluate import fetch,load
NAMES=("empty-32-32","room-64-64-16","random-32-32-20","maze-128-128-2")
def main(root):
    results=[]
    for name in NAMES:
        sources=fetch(name,root);lines,pairs=load(name,root);trials=[]
        for pol in POLICIES:
            a=Planner(lines,pol);rows=[]
            for i,(s,e) in enumerate(pairs):
                start=time.perf_counter();r=a.solve(s,e);dt=time.perf_counter()-start
                rows.append(dict(i=i,start=s,goal=e,seconds=dt,**r))
            trials.append(dict(policy=pol,rows=rows))
        results.append(dict(name=name,sources=sources,trials=trials))
    return results
if __name__=="__main__":
    root=Path(sys.argv[1]);root.mkdir(exist_ok=True)
    print(json.dumps(main(root),separators=(",",":")))
