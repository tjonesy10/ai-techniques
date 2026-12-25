"""A fixed bank of local/relational edit hypotheses over ARC grids."""
from itertools import product
import numpy as np
from runtime.arc_objects import parse,solve as prior_solve
PAINT="mirror-h mirror-v mirror-180 connect-row connect-col bbox-fill bbox-outline holes extend-row extend-col dilate4 dilate8".split()
OTHER="gravity-down gravity-up gravity-left gravity-right remove-singleton remove-min remove-max".split()
PROGRAMS=[(bg,op,m) for bg in (0,1) for op,m in list(product(PAINT,(0,1)))+[(op,0) for op in OTHER]]
N4=((-1,0),(1,0),(0,-1),(0,1))
N8=tuple((dy,dx) for dy in (-1,0,1) for dx in (-1,0,1) if dy or dx)

def edit(g,program):
    bgmode,op,marker=program
    bg=int(np.bincount(g.ravel(),minlength=10).argmax()) if bgmode else 0
    h,w=g.shape;a=g.copy()
    if op.startswith("gravity"):
        vertical=op in ("gravity-down","gravity-up")
        src=g.T if vertical else g;out=a.T if vertical else a
        for x,line in enumerate(src):
            vals=line[line!=bg];out[x,:]=bg
            if len(vals):out[x,-len(vals):] = vals if op in ("gravity-down","gravity-right") else bg
            if op in ("gravity-up","gravity-left"):out[x,:len(vals)]=vals
        return a
    if op.startswith("remove"):
        _,objs=parse(g,(bgmode,4,0))
        if not objs:return a
        threshold=1 if op=="remove-singleton" else (min if op=="remove-min" else max)(map(len,objs))
        for obj in objs:
            if len(obj)==threshold:
                for p in obj:a[p]=bg
        return a
    proposals={}
    def propose(y,x,c):
        if 0<=y<h and 0<=x<w and g[y,x]==bg:proposals.setdefault((y,x),set()).add(int(c))
    nonbg=list(map(tuple,np.argwhere(g!=bg)))
    if op.startswith("mirror"):
        for y,x in nonbg:
            dest=(y,w-1-x) if op=="mirror-h" else (h-1-y,x) if op=="mirror-v" else (h-1-y,w-1-x)
            propose(*dest,g[y,x])
    elif op.startswith(("connect","extend")):
        vertical=op.endswith("col")
        lines=g.T if vertical else g
        for i,line in enumerate(lines):
            colors=set(map(int,line))-{bg}
            for c in colors:
                loc=np.flatnonzero(line==c)
                if op.startswith("connect") and len(loc)>=2:indices=range(int(loc[0]),int(loc[-1])+1)
                elif op.startswith("extend") and len(colors)==1:indices=range(len(line))
                else:continue
                for j in indices:propose(j,i,c) if vertical else propose(i,j,c)
    elif op.startswith("bbox"):
        _,objs=parse(g,(bgmode,4,0))
        for o in objs:
            yy,xx=zip(*o);y0,y1=min(yy),max(yy);x0,x1=min(xx),max(xx);c=g[o[0]]
            for y in range(y0,y1+1):
                for x in range(x0,x1+1):
                    if op=="bbox-fill" or y in (y0,y1) or x in (x0,x1):propose(y,x,c)
    elif op=="holes":
        seen=set();todo=set(map(tuple,np.argwhere(g==bg)))
        while todo:
            p=todo.pop();stack=[p];region=[p];boundary=set();edge=False
            while stack:
                y,x=stack.pop();edge|=y in (0,h-1) or x in (0,w-1)
                for dy,dx in N4:
                    q=y+dy,x+dx
                    if q in todo:todo.remove(q);stack.append(q);region.append(q)
                    elif 0<=q[0]<h and 0<=q[1]<w and g[q]!=bg:boundary.add(int(g[q]))
            if not edge and len(boundary)==1:
                for y,x in region:propose(y,x,next(iter(boundary)))
    elif op.startswith("dilate"):
        for y,x in nonbg:
            for dy,dx in N4 if op=="dilate4" else N8:propose(y+dy,x+dx,g[y,x])
    else:raise ValueError(op)
    if any(len(c)>1 for c in proposals.values()):return None
    for p,c in proposals.items():a[p]=10 if marker else next(iter(c))
    return a

def bank(t):
    demos=[(np.array(d["input"],dtype=np.int8),np.array(d["output"],dtype=np.int8)) for d in t["train"]]
    tests=[np.array(g,dtype=np.int8) for g in t["test"]];calls=0;cost=[];candidates=[]
    for i,p in enumerate(PROGRAMS,1):
        fit={};identity=True;ok=True
        for x,y in demos:
            calls+=1;a=edit(x,p)
            if a is None:ok=False;break
            identity=identity and np.array_equal(a,y)
            if a.shape!=y.shape:ok=False;break
            for k,v in zip(a.ravel(),y.ravel()):
                k,v=int(k),int(v)
                if k in fit and fit[k]!=v:ok=False;break
                fit[k]=v
            if not ok:break
        pred=[]
        if ok:
            for x in tests:
                calls+=1;a=edit(x,p)
                if a is None or (identity and np.any(a>9)) or (not identity and any(int(k) not in fit for k in np.unique(a))):ok=False;break
                pred.append(a.tolist() if identity else [[fit[int(v)] for v in row] for row in a])
        if ok:candidates.append(dict(attempt=i,program=list(p),mapping=None if identity else sorted([k,v] for k,v in fit.items()),prediction=pred))
        cost.append(calls)
    return dict(candidates=candidates,calls=cost)

def solve(t):
    r=prior_solve(t);g,o=r["grid"],r["object"];e=bank(t)
    gc,oc,ec=(x["candidates"] for x in (g,o,e));prior=gc+oc
    gn,on,en=(len(x["calls"]) for x in (g,o,e))
    def first(c):return c[0] if c else None
    def agree(c):return c[0] if c and all(x["prediction"]==c[0]["prediction"] for x in c) else None
    gf,of,ef=map(first,(gc,oc,ec));pf=gf or of
    ga=gf["attempt"] if gf else gn;oa=0 if gf else of["attempt"] if of else on;ea=ef["attempt"] if ef else en
    def d(c,i,j,k):
        return dict(prediction=c["prediction"] if c else None,grid_attempts=i,object_attempts=j,edit_attempts=k,grid_calls=g["calls"][i-1] if i else 0,object_calls=o["calls"][j-1] if j else 0,edit_calls=e["calls"][k-1] if k else 0,parser_builds=o["parses"][j-1] if j else 0)
    policies={"copy":dict(d(None,0,0,0),prediction=t["test"]),
              "prior_first":d(pf,ga,oa,0),"prior_consensus":d(agree(prior),gn,on,0),
              "edit_first":d(ef,0,0,ea),"edit_consensus":d(agree(ec),0,0,en),
              "prior_then_edit":d(pf,ga,oa,0) if pf else d(ef,gn,on,ea),
              "edit_then_prior":d(ef,0,0,ea) if ef else d(pf,ga,oa,en),
              "union_consensus":d(agree(prior+ec),gn,on,en)}
    return dict(grid=g,object=o,edit=e,policies=policies)
