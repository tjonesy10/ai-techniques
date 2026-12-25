"""Independent Blocksworld oracle: physical stacks, not STRIPS transition code."""
import argparse,json,re
from collections import deque
from pathlib import Path
from hashlib import sha256

def problem(text):
    text=re.sub(r";[^\n]*","",text.lower())
    obj=tuple(sorted(re.search(r"\(:objects\s+([^)]*)\)",text).group(1).split()))
    i=text.index("(:init");g=text.index("(:goal")
    def facts(s):return {tuple(x.split()) for x in re.findall(r"\(([a-z][a-z0-9 -]*)\)",s) if x.split()[0] in ("on","ontable","clear","holding","handempty")}
    initial=facts(text[i:g]);goal=facts(text[g:])
    supports={}
    for f in initial:
        if f[0]=="ontable":supports[f[1]]="table"
        elif f[0]=="on":supports[f[1]]=f[2]
        elif f[0]=="holding":supports[f[1]]="hand"
    s=tuple(supports[o] for o in obj)
    assert facts_for(obj,s)==initial
    return obj,s,goal


def facts_for(objects,s):
    held=[o for o,p in zip(objects,s) if p=="hand"];assert len(held)<=1
    below=[p for p in s if p not in ("table","hand")]
    assert len(set(below))==len(below) and all(p in objects and p not in held for p in below)
    f=set()
    for o,p in zip(objects,s):
        if p=="table":f.add(("ontable",o))
        elif p=="hand":f.add(("holding",o))
        else:
            f.add(("on",o,p))
            trail={o};x=p
            while x in objects:
                assert x not in trail;trail.add(x);x=s[objects.index(x)]
        if o not in below and p!="hand":f.add(("clear",o))
    if not held:f.add(("handempty",))
    return f


def moves(objects,s):
    held=next((i for i,p in enumerate(s) if p=="hand"),None)
    clear=[i for i,o in enumerate(objects) if o not in s and s[i]!="hand"]
    if held is None:
        for i in clear:
            step=("pick-up",objects[i]) if s[i]=="table" else ("unstack",objects[i],s[i])
            z=list(s);z[i]="hand";yield step,tuple(z)
    else:
        z=list(s);z[held]="table";yield ("put-down",objects[held]),tuple(z)
        for i in clear:
            z=list(s);z[held]=objects[i];yield ("stack",objects[held],objects[i]),tuple(z)


def replay(objects,s,goal,plan):
    for i,a in enumerate(plan):
        available=dict(moves(objects,s))
        if tuple(a) not in available:return False,False,i,s
        s=available[tuple(a)]
    return True,goal<=facts_for(objects,s),None,s


def optimum(objects,s,goal):
    q=deque([(s,0)]);seen={s}
    while q:
        state,n=q.popleft()
        if goal<=facts_for(objects,state):return n
        for _,t in moves(objects,state):
            if t not in seen:seen.add(t);q.append((t,n+1))
    return None


def check(data,rows):
    seen=set();controls=0;totals={"pairs":0,"changed":0,"valid_stale":0,"reused":0,"stale_invalid":0,"repaired":0,
        "bfs_expanded":0,"astar_expanded":0,"bfs_ns":0,"astar_ns":0,"fresh_expanded":0,"checked_expanded":0,"fresh_ns":0,"checked_ns":0,"event_cases":0,"event_stale_invalid":0,"event_suboptimal_reuse":0,"excess_reused_steps":0}
    for r in rows:
        key=r["file"];assert key not in seen;seen.add(key)
        p=data/key;assert sha256(p.read_bytes()).hexdigest()==r["source_sha"]
        objects,initial,goal=problem(p.read_text())
        truth=optimum(objects,initial,goal)
        for m in ("bfs","astar"):
            sol=r[m];assert sol["plan"] is not None and len(sol["plan"])==truth
            v,g,_,_=replay(objects,initial,goal,sol["plan"]);assert v and g
            totals[m+"_expanded"]+=sol["expanded"];totals[m+"_ns"]+=sol["elapsed_ns"]
        totals["pairs"]+=1
        for x in r["changes"]:
            prefix=x["prefix"];suffix=x["suffix"];assert prefix+suffix==r["bfs"]["plan"]
            v,_,_,before=replay(objects,initial,goal,prefix);assert v
            v,_,_,now=replay(objects,before,goal,x["event"]);assert v
            assert sorted(map(list,facts_for(objects,now)))==x["state"]
            valid,reached,err,_=replay(objects,now,goal,suffix)
            assert [valid,reached,err]==[x["stale"]["valid"],x["stale"]["goal"],x["stale"]["first_error"]]
            fresh=x["fresh"];v,g,_,_=replay(objects,now,goal,fresh["plan"]);assert v and g and len(fresh["plan"])==optimum(objects,now,goal)
            checked=x["checked"];v,g,_,_=replay(objects,now,goal,checked["plan"]);assert v and g
            if valid and reached:assert checked["plan"]==suffix and checked["expanded"]==0;totals["valid_stale"]+=1;totals["reused"]+=1
            else:assert checked["plan"]==fresh["plan"] and checked["expanded"]==fresh["expanded"];totals["stale_invalid"]+=1;totals["repaired"]+=1
            totals["changed"]+=1
            if x["event"]:
                totals["event_cases"]+=1
                totals["event_stale_invalid"]+=not (valid and reached)
                if valid and reached:
                    excess=len(checked["plan"])-len(fresh["plan"])
                    assert excess>=0
                    totals["event_suboptimal_reuse"]+=excess>0
                    totals["excess_reused_steps"]+=excess
            totals["fresh_expanded"]+=fresh["expanded"];totals["checked_expanded"]+=checked["expanded"]
            totals["fresh_ns"]+=fresh["elapsed_ns"];totals["checked_ns"]+=checked["elapsed_ns"]
        # Independent invalid action and suboptimal/non-goal controls.
        invalid=[["stack",objects[0],objects[0]]]+r["bfs"]["plan"]
        assert not replay(objects,initial,goal,invalid)[0];controls+=1
        if truth:
            assert not replay(objects,initial,goal,[])[1];controls+=1
    assert seen=={f"basic-{i}.pddl" for i in (11,29,43,61,79,97,119,137,157,179,211,257,307,353,401,457)}|{f"three-{i}.pddl" for i in (7,13,19,23,31,37,41,47,53,59,67,71,79,83,89,97)}
    totals["controls"]=controls
    return totals
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--data",type=Path,required=True);p.add_argument("--run",type=Path,required=True);a=p.parse_args()
    rows=json.loads((a.run/"outcomes.json").read_text());t=check(a.data,rows)
    from copy import deepcopy
    bad=deepcopy(rows);bad[0]["bfs"]["plan"]=[["stack","a","a"]]
    try:check(a.data,bad)
    except AssertionError:pass
    else:raise AssertionError("corrupt plan accepted")
    t["tampered_log_controls"]=1;print(json.dumps(t,indent=2))
