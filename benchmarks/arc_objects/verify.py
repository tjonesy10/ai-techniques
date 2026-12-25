"""Independent union-find object parser and policy/label scorer."""
import json,sys,time,copy
from collections import Counter
from itertools import product
from pathlib import Path
from benchmarks.arc_programs.verify import reference as grid_reference

SPECS=list(product(range(2),(4,8),range(2)))
NAMES="largest smallest leftmost rightmost topmost bottommost unique-shape unique-color-set all".split()
OUTPUTS="masked-crop raw-crop masked-full".split()
BANK=list(product(SPECS,NAMES,OUTPUTS))

def components(grid,spec):
    bgmode,conn,mixed=spec
    counts=Counter(v for row in grid for v in row)
    bg=min(counts,key=lambda x:(-counts[x],x)) if bgmode else 0
    parent={(y,x):(y,x) for y,row in enumerate(grid) for x,v in enumerate(row) if v!=bg}
    def find(p):
        while p!=parent[p]:
            parent[p]=parent[parent[p]];p=parent[p]
        return p
    for y,x in parent:
        for dy,dx in ((0,-1),(-1,0),(-1,-1),(-1,1))[:2 if conn==4 else 4]:
            q=y+dy,x+dx
            if q in parent and (mixed or grid[y][x]==grid[q[0]][q[1]]):parent[find(q)]=find((y,x))
    groups={}
    for p in parent:groups.setdefault(find(p),[]).append(p)
    return bg,[frozenset(v) for v in groups.values()]

def render(grid,bg,groups,selector,projection):
    if not groups:return None
    if selector!="all":
        rows=[]
        for obj in groups:
            yy,xx=zip(*obj);box=min(yy),max(yy),min(xx),max(xx)
            shape=frozenset((y-box[0],x-box[2]) for y,x in obj)
            colors=frozenset(grid[y][x] for y,x in obj)
            rows.append((obj,len(obj),box,shape,colors))
        if selector.startswith("unique"):
            i=3 if selector=="unique-shape" else 4
            matches=Counter(r[i] for r in rows);winners=[r[0] for r in rows if matches[r[i]]==1]
        else:
            def value(r):
                _,area,(top,bot,left,right),_,_=r
                return {"largest":-area,"smallest":area,"leftmost":left,"rightmost":-right,"topmost":top,"bottommost":-bot}[selector]
            best=min(map(value,rows));winners=[r[0] for r in rows if value(r)==best]
        if len(winners)!=1:return None
        groups=winners
    selected=set().union(*groups);yy,xx=zip(*selected)
    h,w=len(grid),len(grid[0])
    if projection=="masked-full":ys=range(h);xs=range(w)
    else:ys=range(min(yy),max(yy)+1);xs=range(min(xx),max(xx)+1)
    return tuple(tuple(grid[y][x] if projection=="raw-crop" or (y,x) in selected else bg for x in xs) for y in ys)

def object_reference(t):
    tup=lambda g:tuple(tuple(r) for r in g)
    demo=[(tup(d["input"]),tup(d["output"])) for d in t["train"]]
    test=list(map(tup,t["test"]))
    calls=0;cache={};cost=[];parses=[];candidates=[]
    for n,(spec,sel,proj) in enumerate(BANK,1):
        def transform(g):
            nonlocal calls
            calls+=1;k=(g,spec)
            if k not in cache:cache[k]=components(g,spec)
            bg,groups=cache[k];return render(g,bg,groups,sel,proj)
        pairs=set();identity=True;valid=True
        for a,b in demo:
            x=transform(a)
            if x is None or (len(x),len(x[0]))!=(len(b),len(b[0])):valid=False;break
            identity=identity and x==b
            pairs.update((u,v) for rr,ss in zip(x,b) for u,v in zip(rr,ss))
            if len(pairs)!=len({u for u,v in pairs}):valid=False;break
        mapping=dict(pairs);pred=[]
        if valid:
            for a in test:
                x=transform(a)
                if x is None or not identity and not {v for r in x for v in r}<=mapping.keys():valid=False;break
                pred.append([list(r) if identity else [mapping[v] for v in r] for r in x])
        if valid:candidates.append(dict(attempt=n,program=[list(spec),sel,proj],mapping=None if identity else sorted([u,v] for u,v in pairs),prediction=pred))
        cost.append(calls);parses.append(len(cache))
    return dict(candidates=candidates,calls=cost,parses=parses)

def decisions(t,g,o):
    gc,oc=g["candidates"],o["candidates"];gn,on=len(g["calls"]),len(o["calls"])
    def pick(bank,unanimous=False):
        if not bank:return None
        if unanimous and any(c["prediction"]!=bank[0]["prediction"] for c in bank):return None
        return bank[0]
    def pack(c,ga,oa):
        return {"prediction":None if c is None else c["prediction"],"grid_attempts":ga,"object_attempts":oa,
                "grid_calls":g["calls"][ga-1] if ga else 0,"object_calls":o["calls"][oa-1] if oa else 0,"parser_builds":o["parses"][oa-1] if oa else 0}
    a,b=pick(gc),pick(oc);ai=a["attempt"] if a else gn;bi=b["attempt"] if b else on
    return {"copy":{**pack(None,0,0),"prediction":t["test"]},"grid_first":pack(a,ai,0),"object_first":pack(b,0,bi),
            "grid_then_object":pack(a,ai,0) if a else pack(b,gn,bi),"object_then_grid":pack(b,0,bi) if b else pack(a,ai,on),
            "grid_consensus":pack(pick(gc,True),gn,0),"object_consensus":pack(pick(oc,True),0,on),"union_consensus":pack(pick(gc+oc,True),gn,on)}

def check(row,t,g,o):
    assert row["id"]==t["id"]
    assert row["grid"]==g and row["object"]==o
    assert row["policies"]==decisions(t,g,o)

def main(rows,inputs,labels):
    assert len(rows)==len(inputs)==120 and set(labels)=={t["id"] for t in inputs}
    stats={};coverage=Counter();corrupt=0;total_candidates=Counter();tests=0
    for row,t in zip(rows,inputs):
        gc,cost=grid_reference(t);g=dict(candidates=gc,calls=cost);o=object_reference(t);check(row,t,g,o)
        oc=o["candidates"];gold=labels[t["id"]];tests+=len(gold)
        coverage["grid"]+=bool(gc);coverage["object"]+=bool(oc);coverage["union"]+=bool(gc or oc)
        coverage["object_only"]+=bool(oc and not gc);coverage["grid_only"]+=bool(gc and not oc)
        for key,c in (("grid",gc),("object",oc),("union",gc+oc)):
            total_candidates[key]+=len(c);coverage[key+"_gold_candidate"]+=any(v["prediction"]==gold for v in c)
            coverage[key+"_ambiguous"]+=len({json.dumps(v["prediction"],separators=(",",":")) for v in c})>1
        for k,r in row["policies"].items():
            s=stats.setdefault(k,Counter());p=r["prediction"]
            s["correct"]+=p==gold;s["wrong"]+=p is not None and p!=gold;s["abstained"]+=p is None
            for field in ("grid_attempts","object_attempts","grid_calls","object_calls","parser_builds"):s[field]+=r[field]
        if row is rows[0]:
            for mut in ("id","grid","object","parses","prediction","calls"):
                m=copy.deepcopy(row)
                if mut=="id":m["id"]="invalid"
                elif mut in ("grid","object"):m[mut]["candidates"].append({})
                elif mut=="parses":m["object"]["parses"][0]=-1
                elif mut=="prediction":m["policies"]["copy"]["prediction"]=None
                else:m["policies"]["object_first"]["object_calls"]=-1
                try:check(m,t,g,o)
                except AssertionError:corrupt+=1
                else:raise AssertionError("accepted corruption")
    return dict(policies=stats,coverage=coverage,total_candidates=total_candidates,task_count=120,test_grids=tests,verified_grid_trials=120*307,verified_object_trials=120*216,corruptions_rejected=corrupt,candidate_seconds=sum(r["elapsed"] for r in rows))
if __name__=="__main__":
    start=time.monotonic();a,b,c=(json.loads(Path(p).read_text()) for p in sys.argv[1:4]);r=main(a,b,c);r["audit_seconds"]=time.monotonic()-start;print(json.dumps(r,indent=2))
