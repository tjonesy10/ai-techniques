"""Generated grid navigation. Distances are learned; A* primary f is exact."""
from collections import deque
from heapq import heappop,heappush
import random,json,hashlib
import numpy as np

N=10
def neighbors(v,blocked):
    r,c=divmod(v,N)
    return [a*N+b for a,b in ((r-1,c),(r,c-1),(r,c+1),(r+1,c))
            if 0<=a<N and 0<=b<N and a*N+b not in blocked]

def manhattan(a,b):
    r,c=divmod(a,N);s,t=divmod(b,N)
    return abs(r-s)+abs(c-t)

def distances(goal,blocked):
    dist={goal:0};q=deque([goal])
    while q:
        x=q.popleft()
        for y in neighbors(x,blocked):
            if y not in dist:dist[y]=dist[x]+1;q.append(y)
    return dist

def signature(m):
    return hashlib.sha256(json.dumps(m,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def maps(seed,n,densities,seen):
    rng=random.Random(seed);rows=[]
    while len(rows)<n:
        a,b=rng.sample(range(N*N),2);d=densities[len(rows)%len(densities)]
        blocked=sorted(v for v in range(N*N) if v not in (a,b) and rng.random()<d)
        if a not in distances(b,set(blocked)):continue
        m={"start":a,"goal":b,"blocked":blocked}
        sig=signature(m)
        if sig in seen:continue
        seen.add(sig);rows.append(m)
    return rows

def features(cells,goal,blocked):
    gr,gc=divmod(goal,N)
    rowcounts=[sum(r*N+c in blocked for c in range(N)) for r in range(N)]
    colcounts=[sum(r*N+c in blocked for r in range(N)) for c in range(N)]
    rows=[]
    for x in cells:
        r,c=divmod(x,N)
        local=[int(not (0<=r+dr<N and 0<=c+dc<N) or (r+dr)*N+c+dc in blocked)
               for dr in range(-2,3) for dc in range(-2,3)]
        rows.append([manhattan(x,goal),gr-r,gc-c,r,c,gr,gc,*local,*rowcounts,*colcounts])
    return np.asarray(rows,dtype=np.float32)

def prediction(m,model):
    blocked=set(m["blocked"]);cells=[x for x in range(N*N) if x not in blocked]
    return dict(zip(cells,model.predict(features(cells,m["goal"],blocked)).tolist()))

def valid(m,p):
    if not p or p[0]!=m["start"] or p[-1]!=m["goal"] or len(set(p))!=len(p):return False
    blocked=set(m["blocked"])
    return all(type(a) is int and 0<=a<N*N and a not in blocked for a in p) and all(y in neighbors(x,blocked) for x,y in zip(p,p[1:]))

def greedy(m,score):
    a,b=m["start"],m["goal"];blocked=set(m["blocked"]);p=[a];seen={a}
    for _ in range(32):
        opts=[x for x in neighbors(p[-1],blocked) if x not in seen]
        if not opts:break
        x=min(opts,key=lambda x:(score(x),manhattan(x,b),x));p.append(x);seen.add(x)
        if x==b:break
    return p

def astar(m,tie):
    a,b=m["start"],m["goal"];blocked=set(m["blocked"])
    q=[(manhattan(a,b),tie(a),a,0)];best={a:0};parent={};expanded=0
    while q:
        f,_,x,g=heappop(q)
        if best[x]!=g:continue
        expanded+=1
        if x==b:
            p=[x]
            while x!=a:x=parent[x];p.append(x)
            return p[::-1],expanded
        for y in neighbors(x,blocked):
            ng=g+1
            if ng<best.get(y,10**9):
                best[y]=ng;parent[y]=x;heappush(q,(ng+manhattan(y,b),tie(y),y,ng))
    raise ValueError("connected maps only")

POLICIES=("greedy","learned-greedy","greedy-cascade","learned-cascade","exact","learned-tie")
def solve(m,policy,model):
    base=lambda x:manhattan(x,m["goal"])
    pred=prediction(m,model) if policy.startswith("learned") else {}
    score=(lambda x:pred[x]) if pred else base
    p=None;proposal=None;expanded=0;steps=0;fallback=False
    if policy in ("exact","learned-tie"):
        p,expanded=astar(m,score)
    else:
        proposal=greedy(m,score);steps=len(proposal)-1
        good=valid(m,proposal)
        if policy.endswith("cascade") and (not good or steps*100>115*base(m["start"])):
            p,expanded=astar(m,base);fallback=True
        elif good:p=proposal
    accepted=valid(m,p)
    return {"path":p if accepted else None,"proposal":proposal,"steps":steps,"expanded":expanded,
            "predicted_rows":len(pred),"fallback":fallback}
