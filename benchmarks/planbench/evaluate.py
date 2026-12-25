"""Pinned public instances; matched exact search and verified plan suffix reuse."""
import argparse,json
from pathlib import Path
from hashlib import sha256
import sys,time
from datetime import datetime,timezone
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from src.strips import parse,apply,replay,search

IDS=(11,29,43,61,79,97,119,137,157,179,211,257,307,353,401,457)
SMALL=(7,13,19,23,31,37,41,47,53,59,67,71,79,83,89,97)
FILES=[f"basic-{x}.pddl" for x in IDS]+[f"three-{x}.pddl" for x in SMALL]

def planned(init,goal,actions,heuristic):
    t=time.perf_counter_ns();r=search(init,goal,actions,heuristic);return {**r,"elapsed_ns":time.perf_counter_ns()-t}
def plain(r):return json.loads(json.dumps(r))
def main(data,out):
    started=datetime.now(timezone.utc).isoformat();domain=(data/"domain.pddl").read_text();rows=[]
    for name in FILES:
        path=data/name;objects,init,goal,actions=parse(domain,path.read_text())
        bfs=planned(init,goal,actions,False);astar=planned(init,goal,actions,True);assert bfs["plan"] is not None and astar["plan"] is not None
        plan=bfs["plan"];changes=[]
        # Halfway and early checkpoint, one deterministic alternate legal action.
        for position in sorted({min(1,len(plan)),len(plan)//2}):
            prefix=plan[:position];suffix=plan[position:]
            before=replay(init,goal,actions,prefix)["state"]
            candidates=[a for a in actions if a.pre<=before and (not suffix or a.name!=suffix[0])]
            # Unchanged state and one legal unexpected action if available.
            for event in [(),*((a.name,) for a in candidates[:1])]:
                now=replay(before,goal,actions,event)["state"]
                stale=replay(now,goal,actions,suffix)
                fresh=planned(now,goal,actions,True)
                t=time.perf_counter_ns();checked_stale=replay(now,goal,actions,suffix)
                checked={"plan":suffix,"expanded":0,"generated":0} if checked_stale["valid"] and checked_stale["goal"] else search(now,goal,actions,True)
                checked["elapsed_ns"]=time.perf_counter_ns()-t
                changes.append({"prefix":prefix,"suffix":suffix,"event":event,"state":sorted(map(list,now)),
                    "stale":{k:stale[k] for k in ("valid","goal","first_error")},"fresh":fresh,"checked":checked})
        rows.append({"file":name,"source_sha":sha256(path.read_bytes()).hexdigest(),"bfs":bfs,"astar":astar,"changes":changes})
    out.mkdir(parents=True,exist_ok=False)
    (out/"outcomes.json").write_text(json.dumps(plain(rows),indent=2)+"\n")
    (out/"meta.json").write_text(json.dumps({"started_at":started,"completed_at":datetime.now(timezone.utc).isoformat(),"domain_sha":sha256((data/"domain.pddl").read_bytes()).hexdigest(),"cases":len(rows)},indent=2)+"\n")
    print(len(rows),sum(len(r["changes"]) for r in rows))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args();main(a.data,a.out)
