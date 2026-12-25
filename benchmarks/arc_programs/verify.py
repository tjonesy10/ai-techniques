"""Independent tuple DSL and label scoring. No candidate imports."""
import json,sys,time,copy
from collections import Counter
from itertools import product
from pathlib import Path
OPS="id r90 r180 r270 flip_h flip_v transpose anti crop0 cropmajor scale2 scale3 tile2 tile3 top bottom left right".split()
PROGRAMS=[(op,) for op in OPS]+list(product(OPS[1:],repeat=2))
def op(g,name):
    h,w=len(g),len(g[0])
    if name=="id":a=g
    elif name=="r90":a=tuple(tuple(g[y][x] for y in range(h)) for x in range(w-1,-1,-1))
    elif name=="r180":a=tuple(tuple(reversed(r)) for r in reversed(g))
    elif name=="r270":a=tuple(tuple(g[y][x] for y in range(h-1,-1,-1)) for x in range(w))
    elif name=="flip_h":a=tuple(tuple(reversed(r)) for r in g)
    elif name=="flip_v":a=tuple(reversed(g))
    elif name=="transpose":a=tuple(tuple(g[y][x] for y in range(h)) for x in range(w))
    elif name=="anti":a=tuple(tuple(g[y][x] for y in range(h-1,-1,-1)) for x in range(w-1,-1,-1))
    elif name in ("crop0","cropmajor"):
        counts=Counter(v for r in g for v in r);bg=0 if name=="crop0" else min(counts,key=lambda v:(-counts[v],v))
        pts=[(y,x) for y in range(h) for x in range(w) if g[y][x]!=bg]
        if not pts:return None
        a=tuple(r[min(x for y,x in pts):max(x for y,x in pts)+1] for r in g[min(y for y,x in pts):max(y for y,x in pts)+1])
    elif name.startswith("scale"):
        f=int(name[-1]);a=tuple(tuple(v for v in r for _ in range(f)) for r in g for _ in range(f))
    elif name.startswith("tile"):
        f=int(name[-1]);a=tuple(r*f for r in g*f)
    elif name in ("top","bottom"):
        if h%2:return None
        a=g[:h//2] if name=="top" else g[h//2:]
    elif name in ("left","right"):
        if w%2:return None
        a=tuple(r[:w//2] if name=="left" else r[w//2:] for r in g)
    else:raise AssertionError(name)
    return a if 1<=len(a)<=30 and 1<=len(a[0])<=30 else None
def reference(t):
    grid=lambda a:tuple(tuple(r) for r in a)
    demos=[(grid(d["input"]),grid(d["output"])) for d in t["train"]];tests=list(map(grid,t["test"]))
    calls=0;cost=[];candidates=[]
    for n,program in enumerate(PROGRAMS,1):
        def transform(g):
            nonlocal calls
            for name in program:
                calls+=1;g=op(g,name)
                if g is None:break
            return g
        fits={};identity=True;good=True
        for x,y in demos:
            a=transform(x)
            if a is None or len(a)!=len(y) or len(a[0])!=len(y[0]):good=False;break
            identity=identity and a==y
            for ar,yr in zip(a,y):
                for k,v in zip(ar,yr):
                    if k in fits and fits[k]!=v:good=False
                    fits[k]=v
            if not good:break
        pred=[]
        if good:
            for g in tests:
                a=transform(g)
                if a is None or (not identity and any(v not in fits for r in a for v in r)):good=False;break
                pred.append([list(r) if identity else [fits[v] for v in r] for r in a])
        if good:candidates.append(dict(attempt=n,program=list(program),mapping=None if identity else sorted([k,v] for k,v in fits.items()),prediction=pred))
        cost.append(calls)
    return candidates,cost
def check(row,t,candidates,cost):
    assert row["id"]==t["id"] and row["candidates"]==candidates and row["cumulative_calls"]==cost
    a=candidates[0] if candidates else None
    shallow=a if a and a["attempt"]<=18 else None
    unanimous=a if a and all(c["prediction"]==a["prediction"] for c in candidates) else None
    expected={"copy":{"prediction":t["test"],"attempts":0,"calls":0}}
    for policy,c,n in (("shallow",shallow,shallow["attempt"] if shallow else 18),("shallow_first",a,a["attempt"] if a else len(PROGRAMS)),("consensus",unanimous,len(PROGRAMS))):
        expected[policy]=dict(prediction=c["prediction"] if c else None,attempts=n,calls=cost[n-1])
    assert row["policies"]==expected
def main(data,inputs,labels):
    assert len(data)==len(inputs)==120 and set(labels)=={t["id"] for t in inputs}
    stats={k:dict(correct=0,wrong=0,abstained=0,attempts=0,calls=0,exact_grids=0) for k in ("copy","shallow","shallow_first","consensus")}
    ambiguous=0;has_candidate=0;rejected=0;total_candidates=0;test_grids=0
    for row,t in zip(data,inputs):
        candidates,cost=reference(t);check(row,t,candidates,cost)
        total_candidates+=len(candidates);has_candidate+=bool(candidates)
        ambiguous+=bool(candidates and any(c["prediction"]!=candidates[0]["prediction"] for c in candidates))
        gold=labels[t["id"]];test_grids+=len(gold)
        for k,r in row["policies"].items():
            st=stats[k];p=r["prediction"];st["attempts"]+=r["attempts"];st["calls"]+=r["calls"]
            st["correct" if p==gold else "abstained" if p is None else "wrong"]+=1
            if p is not None:st["exact_grids"]+=sum(a==b for a,b in zip(p,gold))
        if row is data[0]:
            for key in ("id","candidates","cumulative_calls","prediction","attempts","calls"):
                mutant=copy.deepcopy(row)
                if key=="id":mutant[key]="bad"
                elif key=="candidates":mutant[key].append({})
                elif key=="cumulative_calls":mutant[key][0]=-1
                else:mutant["policies"]["copy"][key]=-1
                try:check(mutant,t,candidates,cost)
                except AssertionError:rejected+=1
                else:raise AssertionError("corruption accepted")
    return dict(policies=stats,task_count=120,test_grid_count=test_grids,has_candidate=has_candidate,ambiguous=ambiguous,total_candidates=total_candidates,corruptions_rejected=rejected,verified_programs=120*len(PROGRAMS),candidate_elapsed=sum(r["elapsed"] for r in data))
if __name__=="__main__":
    start=time.perf_counter()
    a,b,c=(json.loads(Path(p).read_text()) for p in sys.argv[1:4])
    r=main(a,b,c);r["audit_seconds"]=time.perf_counter()-start;print(json.dumps(r,indent=2))
