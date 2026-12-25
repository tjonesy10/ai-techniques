import json,time,sys
from pathlib import Path
from runtime.map_memory import Map
from runtime.map_investment import Investment
from benchmarks.map_memory.evaluate import fetch,load

NAMES=("empty-48-48","room-64-64-8","random-64-64-10","maze-128-128-10")
POLICIES=("never","always","online")
def trial(lines,pairs,horizon,policy):
    g=Map(lines);planner=Investment(horizon,len(g.open));tables=[];setup=0;invest_at=None;rows=[];anchors=[]
    started=time.perf_counter()
    for i in range(horizon):
        if (policy=="always" and i==0) or (policy=="online" and planner.should_invest()):
            if policy=="online":planner.invest()
            anchors,tables,setup=g.landmarks();invest_at=i
        s,e=pairs[i]
        p,n=g.astar(s,e,tables)
        planner.observe(n,len(p))
        rows.append(dict(i=i,start=s,goal=e,path=p,expansions=n,mode="memory" if tables else "plain"))
    return dict(policy=policy,horizon=horizon,invest_at=invest_at,setup=setup,anchors=anchors,rows=rows,elapsed=time.perf_counter()-started)
def main(root):
    results=[]
    for name in NAMES:
        src=fetch(name,root);lines,pairs=load(name,root)
        results.append(dict(name=name,sources=src,trials=[trial(lines,pairs,h,p) for h in (16,128) for p in POLICIES]))
    return results
if __name__=="__main__":
    root=Path(sys.argv[1]);root.mkdir(exist_ok=True)
    print(json.dumps(main(root),separators=(",",":")))
