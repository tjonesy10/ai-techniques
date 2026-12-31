"""Support-certified empirical factorial contrasts; integer hundredths."""
import argparse,csv,gzip,hashlib,itertools,json,time
from fractions import Fraction
from pathlib import Path
from tools import x586_factorial_verify as verifier

N=32
FACTORS=("speed","rate","grit","direction","batch")

def load(path):
    raw=path.read_bytes();rows=list(csv.DictReader(raw.decode().splitlines()))
    source={}
    for r in rows:
        i=int(r["address"])-1;f=tuple(int(r[k]) for k in FACTORS)
        assert i not in source and f==tuple(1 if i&(1<<j) else -1 for j in range(5))
        source[i]=(f,int(r["strength_cents"]),int(r["run_order"]))
    assert set(source)==set(range(N)) and {v[2] for v in source.values()}==set(range(1,33))
    return source,hashlib.sha256(raw).hexdigest()

def queries():
    for k in (1,2):
        for axes in itertools.combinations(range(5),k):
            others=[j for j in range(5) if j not in axes]
            for fixed in itertools.product((-1,1),repeat=len(others)):
                yield ("local",axes,tuple(zip(others,fixed)))
    for mask in range(1,N):
        yield ("global",tuple(j for j in range(5) if mask&(1<<j)),())

def masks():
    yield "full",set(range(N))
    for i in range(N):yield "minus:"+str(i),set(range(N))-{i}
    for m in range(1,N):
        for p in (0,1):
            yield f"fraction:{m}:{p}",{i for i in range(N) if (i&m).bit_count()%2==p}

def weights(query):
    kind,axes,fixed=query
    axis_mask=sum(1<<j for j in axes)
    fix_mask=sum(1<<j for j,_ in fixed)
    fix_value=sum(1<<j for j,v in fixed if v==1)
    keys=[i for i in range(N) if kind=="global" or i&fix_mask==fix_value]
    return {i:Fraction((-1)**(len(axes)-(i&axis_mask).bit_count()),len(keys)//2) for i in keys}

def val(x):return None if x is None else [x.numerator,x.denominator]

def candidate(source,q,available,d,rev):
    w=weights(q)
    if not set(w)<=available:return None
    cells=[[i,source[i][1]] for i in w]
    x=sum((w[i]*v for i,v in cells),Fraction())
    return dict(query=q,allowed=sorted(available),revision=rev,digest=d,cells=cells,value=val(x))

def baseline(source,q,available):
    w=weights(q)
    pos=[source[i][1] for i,o in w.items() if o>0 and i in available]
    neg=[source[i][1] for i,o in w.items() if o<0 and i in available]
    return Fraction(sum(pos),len(pos))-Fraction(sum(neg),len(neg)) if pos and neg else None

def controls(source,d):
    # Synthetic second revision has a duplicated value at an unrelated address.
    source=dict(source);original=source[0];source[2]=(source[2][0],original[1],source[2][2])
    d2=hashlib.sha256(repr(sorted(source.items())).encode()).hexdigest()
    q=next(queries());a=set(source);r=candidate(source,q,a,d2,2);assert verifier.accept(source,q,a,2,d2,r)
    cells=r["cells"];assert cells[0][0]==0 and 2 not in dict(cells)
    cases=[dict(r,cells=[[2,cells[0][1]]]+cells[1:]),dict(r,revision=1),
           dict(r,value=[-r["value"][0],r["value"][1]]),dict(r,value=[r["value"][0]+1,r["value"][1]]),
           dict(r,cells=cells+[[2,source[2][1]]]),dict(r,cells=cells[1:]),dict(r,digest=d),dict(r,cells=cells[:1]*len(cells))]
    return [not verifier.accept(source,q,a,2,d2,x) for x in cases]

def run(path):
    source,d=load(path);qs=list(queries());ms=list(masks())
    result={}
    for arm in ("guard","available"):
        t=time.process_time();wall=time.monotonic();rows=[]
        for name,allowed in ms:
            for n,q in enumerate(qs):
                if arm=="guard":
                    rec=candidate(source,q,allowed,d,1)
                    assert verifier.accept(source,q,allowed,1,d,rec)
                    result_value=None if rec is None else rec["value"]
                else:result_value=val(baseline(source,q,allowed))
                rows.append([name,n,result_value])
        result[arm]=dict(rows=rows,cpu_s=time.process_time()-t,wall_s=time.monotonic()-wall)
    result["controls"]=controls(source,d)
    result["source_sha256"]=d
    return result

def digest(rows):return hashlib.sha256(json.dumps(rows,separators=(",",":")).encode()).hexdigest()

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",required=True);p.add_argument("--out",required=True);a=p.parse_args()
    r=run(Path(a.source));r2=run(Path(a.source))
    r["repeat"]={k:dict(digest=digest(r2[k]["rows"]),cpu_s=r2[k]["cpu_s"],wall_s=r2[k]["wall_s"]) for k in ("guard","available")}
    assert all(digest(r[k]["rows"])==r["repeat"][k]["digest"] for k in ("guard","available"))
    Path(a.out).write_bytes(gzip.compress(json.dumps(r,separators=(",",":")).encode(),mtime=0))
