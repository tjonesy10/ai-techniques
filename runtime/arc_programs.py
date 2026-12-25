"""Small fixed DSL: pure geometry followed by a fitted color map."""
import numpy as np
from itertools import product
OPS=("id","r90","r180","r270","flip_h","flip_v","transpose","anti","crop0","cropmajor","scale2","scale3","tile2","tile3","top","bottom","left","right")
PROGRAMS=[(op,) for op in OPS]+list(product(OPS[1:],repeat=2))
def apply(g,op):
    h,w=g.shape
    if op=="id":a=g
    elif op in ("r90","r180","r270"):a=np.rot90(g,int(op[1:])//90)
    elif op=="flip_h":a=g[:,::-1]
    elif op=="flip_v":a=g[::-1,:]
    elif op=="transpose":a=g.T
    elif op=="anti":a=g.T[::-1,::-1]
    elif op.startswith("crop"):
        bg=0 if op=="crop0" else int(np.bincount(g.ravel(),minlength=10).argmax())
        yy,xx=np.nonzero(g!=bg)
        if len(yy)==0:return None
        a=g[yy.min():yy.max()+1,xx.min():xx.max()+1]
    elif op.startswith("scale"):
        f=int(op[-1]);a=np.repeat(np.repeat(g,f,axis=0),f,axis=1)
    elif op.startswith("tile"):
        f=int(op[-1]);a=np.tile(g,(f,f))
    elif op in ("top","bottom"):
        if h%2:return None
        a=g[:h//2] if op=="top" else g[h//2:]
    elif op in ("left","right"):
        if w%2:return None
        a=g[:,:w//2] if op=="left" else g[:,w//2:]
    else:raise ValueError(op)
    return a if all(1<=n<=30 for n in a.shape) else None

def candidate(program,demos,tests):
    calls=0;fits={};identity=True;out=[]
    def transform(g):
        nonlocal calls
        for op in program:
            calls+=1;g=apply(g,op)
            if g is None:return None
        return g
    for x,y in demos:
        a=transform(x)
        if a is None or a.shape!=y.shape:return None,calls
        if not np.array_equal(a,y):identity=False
        for i,j in zip(a.ravel(),y.ravel()):
            i,j=int(i),int(j)
            if i in fits and fits[i]!=j:return None,calls
            fits[i]=j
    for x in tests:
        a=transform(x)
        if a is None:return None,calls
        if not identity:
            if any(int(v) not in fits for v in np.unique(a)):return None,calls
            lut=np.asarray([fits.get(i,0) for i in range(10)],dtype=np.int8)
            a=lut[a]
        out.append(a.tolist())
    return {"program":list(program),"mapping":None if identity else sorted([k,v] for k,v in fits.items()),"prediction":out},calls

def solve(task):
    demos=[(np.array(d["input"],dtype=np.int8),np.array(d["output"],dtype=np.int8)) for d in task["train"]]
    tests=[np.array(g,dtype=np.int8) for g in task["test"]]
    candidates=[];cost=[];n=0
    for p in PROGRAMS:
        c,k=candidate(p,demos,tests);n+=k;cost.append(n)
        if c is not None:candidates.append({"attempt":len(cost),**c})
    first=candidates[0] if candidates else None
    shallow=first if first and first["attempt"]<=len(OPS) else None
    consensus=first if first and all(c["prediction"]==first["prediction"] for c in candidates) else None
    def result(c,attempt):
        return {"prediction":c["prediction"] if c else None,"attempts":attempt,"calls":cost[attempt-1] if attempt else 0}
    # Shallow search may stop at first exact supported program; deeper search likewise.
    policies={"copy":{"prediction":task["test"],"attempts":0,"calls":0},
              "shallow":result(shallow,shallow["attempt"] if shallow else len(OPS)),
              "shallow_first":result(first,first["attempt"] if first else len(PROGRAMS)),
              "consensus":result(consensus,len(PROGRAMS))}
    return {"candidates":candidates,"cumulative_calls":cost,"policies":policies}
