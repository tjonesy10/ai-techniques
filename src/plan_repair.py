"""Bounded plan repair with exact positive STRIPS suffix regression."""
from collections import deque
from src.strips import apply, replay, search

def requirements(goal, actions, suffix):
    by = {a.name:a for a in actions}
    req = goal
    out = [req]
    for name in reversed(suffix):
        a = by[tuple(name)]
        if req is not None:
            req = None if (req-a.add)&a.delete else a.pre|(req-a.add)
        out.append(req)
    return tuple(reversed(out))

def bridge(init, goal, actions, suffix, depth=2):
    suffix = tuple(map(tuple,suffix))
    reqs = requirements(goal,actions,suffix)
    q = deque([(init,())])
    seen = {init}
    best = None
    expanded = tested = 0
    while q:
        s,prefix = q.popleft()
        for i,req in enumerate(reqs):
            tested += 1
            if req is not None and req<=s:
                plan = prefix+suffix[i:]
                item = (len(plan),plan)
                if best is None or item<best:best=item
        if len(prefix)==depth:continue
        expanded += 1
        for a in actions:
            if a.pre<=s:
                t=apply(s,a)
                if t not in seen:
                    seen.add(t);q.append((t,prefix+(a.name,)))
    if best is not None:
        return {"plan":best[1],"reused":True,"expanded":expanded,"tested":tested}
    result=search(init,goal,actions)
    return {"plan":result["plan"],"reused":False,"expanded":expanded+result["expanded"],"tested":tested}

def whole(init,goal,actions,suffix):
    r=replay(init,goal,actions,suffix)
    if r["valid"] and r["goal"]:
        return {"plan":suffix,"reused":True,"expanded":0,"tested":1}
    r=search(init,goal,actions)
    return {"plan":r["plan"],"reused":False,"expanded":r["expanded"],"tested":1}
