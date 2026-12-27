"""Bounded development comparison; not a GPU kernel reproduction."""
import argparse
import json
import time
import resource
from pathlib import Path
import numpy as np

def prepare(w):
    a,b,c,d = (np.ascontiguousarray(v) for v in (w[:w.shape[0]//2,:w.shape[1]//2],w[:w.shape[0]//2,w.shape[1]//2:],w[w.shape[0]//2:,:w.shape[1]//2],w[w.shape[0]//2:,w.shape[1]//2:]))
    return (a+d,a,b-d,c-a,d,a+b,c+d)

def product(x,p):
    a,b,c,d=x[:len(x)//2,:x.shape[1]//2],x[:len(x)//2,x.shape[1]//2:],x[len(x)//2:,:x.shape[1]//2],x[len(x)//2:,x.shape[1]//2:]
    p1,p2,p3,p4,p5,p6,p7=p
    # Standard Strassen right factors: W11+W22, W11, W12-W22,
    # W21-W11, W22, W11+W12, W21+W22.
    m1=(a+d)@p1
    m2=(c+d)@p2
    m3=a@p3
    m4=d@p4
    m5=(a+b)@p5
    m6=(c-a)@p6
    m7=(b-d)@p7
    out=np.empty((x.shape[0],p1.shape[1]*2),dtype=x.dtype)
    h,n=len(x)//2,p1.shape[1]
    out[:h,:n]=m1+m4-m5+m7
    out[:h,n:]=m3+m5
    out[h:,:n]=m2+m4
    out[h:,n:]=m1-m2+m3+m6
    return out

def fixture(seed,m,k,n,regime):
    rng=np.random.default_rng(np.random.SeedSequence([seed,m,k,n]))
    x=rng.standard_normal((m,k),dtype=np.float32)
    w=rng.standard_normal((k,n),dtype=np.float32)
    if regime=="scaled":
        scale=np.exp2(np.linspace(-5,5,k,dtype=np.float32))
        x*=scale
        w/=scale[:,None]
    return x,w

def timed(fn):
    a,b=time.process_time_ns(),time.perf_counter_ns()
    out=fn()
    return out, (time.process_time_ns()-a, time.perf_counter_ns()-b)

def run(spec):
    records=[]
    for seed in spec["seeds"]:
        for k,n in spec["projections"]:
            for m in spec["rows"]:
                for regime in spec["regimes"]:
                    x,w=fixture(seed,m,k,n,regime)
                    p,prep=timed(lambda:prepare(w))
                    fns={"blas":lambda:x@w,"cached":lambda:product(x,p),"uncached":lambda:product(x,prepare(w))}
                    times={a:[] for a in fns}
                    for _ in range(spec["warmups"]):
                        for fn in fns.values():fn()
                    outputs={}
                    arms=list(fns)
                    for i in range(spec["repeats"]):
                        for arm in arms[i%3:]+arms[:i%3]:
                            outputs[arm],t=timed(fns[arm])
                            times[arm].append(t)
                    ref=x.astype(np.float64)@w.astype(np.float64)
                    indices=[(i*m//13,(i*137+17)%n) for i in range(13)]
                    records.append(dict(seed=seed,m=m,k=k,n=n,regime=regime,prep_ns=prep,cache_bytes=sum(v.nbytes for v in p),weight_bytes=w.nbytes,times_ns=times,errors={a:float(np.linalg.norm(y-ref)/np.linalg.norm(ref)) for a,y in outputs.items()},matches={a:int(np.sum(y.argmax(axis=1)==ref.argmax(axis=1))) for a,y in outputs.items()},samples={a:[[r,c,float(y[r,c])] for r,c in indices] for a,y in outputs.items()}))
    return {"records":records,"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"numpy":np.__version__}
if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("spec");ap.add_argument("output");args=ap.parse_args()
    spec=json.loads(Path(args.spec).read_text());Path(args.output).write_text(json.dumps(run(spec),indent=2)+"\n")
