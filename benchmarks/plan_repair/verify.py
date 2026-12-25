"""Independent enumeration and replay with physical stack representation."""
import argparse,sys,json
from pathlib import Path
from hashlib import sha256
from copy import deepcopy
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from benchmarks.planbench.verify import problem,facts_for,moves,replay,optimum

EXPECTED={f"basic-{x}.pddl" for x in (17,33,47,67,83,101,127,149,167,193,233,269,319,367,419,479)}
def candidate(obj,now,goal,tail,depth):
    paths=[(now,())];best=None
    for level in range(depth+1):
        following=[]
        for s,pre in paths:
            for i in range(len(tail)+1):
                plan=pre+tail[i:]
                v,g,_,_=replay(obj,now,goal,plan)
                if v and g:
                    value=len(plan),plan
                    if best is None or value<best:best=value
            if level<depth:
                following.extend((t,pre+(a,)) for a,t in moves(obj,s))
        paths=following
    return best
def check(data,rows):
    assert {r["file"] for r in rows}==EXPECTED and len(rows)==len(EXPECTED)
    totals={k:dict(valid=0,optimal=0,excess=0,reused=0,expanded=0,tested=0,ns=0) for k in ("fresh","whole","tail","bridge")}
    events=checkpoints=0
    for r in rows:
        path=data/r["file"];assert sha256(path.read_bytes()).hexdigest()==r["sha"]
        obj,init,goal=problem(path.read_text());plan=tuple(map(tuple,r["original"]))
        v,g,_,_=replay(obj,init,goal,plan);assert v and g and len(plan)==optimum(obj,init,goal)
        expected={}
        for pos in sorted({0,2*(len(plan)//4)}):
            checkpoints+=1
            v,_,_,before=replay(obj,init,goal,plan[:pos]);assert v
            for a,s in moves(obj,before):
                for b,now in moves(obj,s):
                    if now!=before:expected[(pos,(a,b))]=now
        for change in r["changes"]:
            pos=change["position"];event=tuple(map(tuple,change["event"]))
            assert (pos,event) in expected
            now=expected.pop((pos,event));tail=plan[pos:];truth=optimum(obj,now,goal)
            valid,reached,_,_=replay(obj,now,goal,tail)
            refs={"whole":(len(tail),tail) if valid and reached else None,"tail":candidate(obj,now,goal,tail,0),"bridge":candidate(obj,now,goal,tail,2),"fresh":None}
            assert set(change["results"])==set(refs)
            for k,z in change["results"].items():
                p=tuple(map(tuple,z["plan"]));v,g,_,_=replay(obj,now,goal,p);assert v and g
                ref=refs[k]
                if ref is None:assert len(p)==truth
                else:assert len(p)==ref[0]
                assert z.get("reused",False)==(ref is not None)
                assert len(p)>=truth
                t=totals[k];t["valid"]+=1;t["optimal"]+=len(p)==truth;t["excess"]+=len(p)-truth
                t["reused"]+=z.get("reused",False);t["expanded"]+=z["expanded"];t["tested"]+=z.get("tested",0);t["ns"]+=z["elapsed_ns"]
            events+=1
        assert not expected
    return {"instances":len(rows),"checkpoints":checkpoints,"events":events,"methods":totals}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--run",type=Path,required=True);a=p.parse_args()
    rows=[json.loads(x) for x in (a.run/"outcomes.jsonl").read_text().splitlines()]
    t=check(a.data,rows)
    for mode in ("plan","event"):
        bad=deepcopy(rows);first=next(r["changes"][0] for r in bad if r["changes"])
        if mode=="plan":first["results"]["bridge"]["plan"]=[["stack","a","a"]]
        else:first["event"]=[["stack","a","a"],["stack","a","a"]]
        try:check(a.data,bad)
        except AssertionError:pass
        else:raise AssertionError("corruption accepted")
    t["corruptions_rejected"]=2
    print(json.dumps(t,indent=2))
