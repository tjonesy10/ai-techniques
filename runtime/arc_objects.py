"""Small bounded object-based hypotheses; no source labels or training across tasks."""
from collections import Counter
from itertools import product
import numpy as np
from runtime.arc_programs import solve as grid_solve

PARSERS=list(product((0,1),(4,8),(0,1)))
SELECTORS=("largest","smallest","leftmost","rightmost","topmost","bottommost","unique-shape","unique-color-set","all")
PROJECTIONS=("masked-crop","raw-crop","masked-full")
PROGRAMS=list(product(PARSERS,SELECTORS,PROJECTIONS))

def parse(g,spec):
    bgmode,conn,group=spec
    bg=int(np.bincount(g.ravel(),minlength=10).argmax()) if bgmode else 0
    todo=set(map(tuple,np.argwhere(g!=bg)));objects=[]
    offsets=[(dy,dx) for dy in (-1,0,1) for dx in (-1,0,1) if (dy or dx) and (conn==8 or abs(dy)+abs(dx)==1)]
    while todo:
        start=min(todo);todo.remove(start);stack=[start];pts=[start]
        while stack:
            y,x=stack.pop()
            for dy,dx in offsets:
                q=(y+dy,x+dx)
                if q in todo and (group or g[q]==g[start]):
                    todo.remove(q);stack.append(q);pts.append(q)
        objects.append(tuple(sorted(pts)))
    return bg,objects

def select(g,objects,name):
    if not objects:return None
    if name=="all":return objects
    if name in ("unique-shape","unique-color-set"):
        def signature(o):
            if name=="unique-color-set":return tuple(sorted({int(g[p]) for p in o}))
            a=min(p[0] for p in o);b=min(p[1] for p in o)
            return tuple((y-a,x-b) for y,x in o)
        signatures=list(map(signature,objects));counts=Counter(signatures)
        chosen=[o for o,s in zip(objects,signatures) if counts[s]==1]
    else:
        def score(o):
            if name=="largest":return -len(o)
            if name=="smallest":return len(o)
            if name=="leftmost":return min(p[1] for p in o)
            if name=="rightmost":return -max(p[1] for p in o)
            if name=="topmost":return min(p[0] for p in o)
            if name=="bottommost":return -max(p[0] for p in o)
            raise ValueError(name)
        scores=list(map(score,objects));best=min(scores);chosen=[o for o,s in zip(objects,scores) if s==best]
    return chosen if len(chosen)==1 else None

def project(g,bg,objects,mode):
    pts=[p for o in objects for p in o]
    y0=min(p[0] for p in pts);y1=max(p[0] for p in pts)+1
    x0=min(p[1] for p in pts);x1=max(p[1] for p in pts)+1
    if mode=="raw-crop":return g[y0:y1,x0:x1]
    a=np.full_like(g,bg)
    for p in pts:a[p]=g[p]
    return a if mode=="masked-full" else a[y0:y1,x0:x1]

def object_bank(task):
    cache={};calls=0;cost=[];parses=[];candidates=[]
    def transform(g,p):
        nonlocal calls
        calls+=1;spec,selector,projection=p;key=(g.shape,g.tobytes(),spec)
        if key not in cache:cache[key]=parse(g,spec)
        bg,objs=cache[key];chosen=select(g,objs,selector)
        return project(g,bg,chosen,projection) if chosen else None
    demos=[(np.array(d["input"],dtype=np.int8),np.array(d["output"],dtype=np.int8)) for d in task["train"]]
    tests=[np.array(g,dtype=np.int8) for g in task["test"]]
    for i,p in enumerate(PROGRAMS,1):
        fits={};identity=True;ok=True
        for x,y in demos:
            a=transform(x,p)
            if a is None or a.shape!=y.shape:ok=False;break
            identity=identity and np.array_equal(a,y)
            for k,v in zip(a.ravel(),y.ravel()):
                k,v=int(k),int(v)
                if k in fits and fits[k]!=v:ok=False;break
                fits[k]=v
            if not ok:break
        pred=[]
        if ok:
            for g in tests:
                a=transform(g,p)
                if a is None or (not identity and any(int(v) not in fits for v in np.unique(a))):ok=False;break
                pred.append(a.tolist() if identity else [[fits[int(v)] for v in row] for row in a])
        if ok:candidates.append({"attempt":i,"program":[list(p[0]),p[1],p[2]],"mapping":None if identity else sorted([k,v] for k,v in fits.items()),"prediction":pred})
        cost.append(calls);parses.append(len(cache))
    return {"candidates":candidates,"calls":cost,"parses":parses}

def solve(task):
    g=grid_solve(task);o=object_bank(task)
    gc=g["candidates"];oc=o["candidates"]
    def first(c):return c[0] if c else None
    def agree(c):return c[0] if c and all(x["prediction"]==c[0]["prediction"] for x in c) else None
    def decision(c,ga,oa):
        return dict(prediction=c["prediction"] if c else None,grid_attempts=ga,object_attempts=oa,grid_calls=g["cumulative_calls"][ga-1] if ga else 0,object_calls=o["calls"][oa-1] if oa else 0,parser_builds=o["parses"][oa-1] if oa else 0)
    gf,of=first(gc),first(oc);gn=len(g["cumulative_calls"]);on=len(o["calls"])
    ga=gf["attempt"] if gf else gn;oa=of["attempt"] if of else on
    policies={"copy":dict(decision(None,0,0),prediction=task["test"]),
              "grid_first":decision(gf,ga,0),"object_first":decision(of,0,oa),
              "grid_then_object":decision(gf,ga,0) if gf else decision(of,gn,oa),
              "object_then_grid":decision(of,0,oa) if of else decision(gf,ga,on),
              "grid_consensus":decision(agree(gc),gn,0),"object_consensus":decision(agree(oc),0,on),
              "union_consensus":decision(agree(gc+oc),gn,on)}
    return {"grid":{"candidates":gc,"calls":g["cumulative_calls"]},"object":o,"policies":policies}
