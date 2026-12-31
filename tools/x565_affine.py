"""Known affine coordinate adapter; no backbone weight changes."""
import argparse, hashlib, json, random, resource, time
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
D = 3072
PINS = ('e3e4416e8080da1e0c99e0330f7797039e45725c5292443f7fd4e520263d3ea4',
        '741d1496c4871df1088e5470e69802d1c94bd01a6b6d7b85c6513e6574e16e77')
AB = ((1,0),(5,13),(7,71),(11,115))

def digest(b):
    return hashlib.sha256(b).hexdigest()

def canon(v):
    return json.dumps(v,sort_keys=True,separators=(',',':')).encode()

def manifest(depth,r):
    a,b=AB[r]
    return dict(depth=depth,epoch=r,kind='affine',a=a,b=b,scale_revision=r,
                shift_revision=r,head=PINS[depth-1])

def require_contract(m,expected,depth,current,raw):
    if (digest(canon(m)) != expected or m != manifest(depth,current)
            or digest(raw) != PINS[depth-1]):
        raise ValueError('revision or artifact')

def load_head(depth):
    path=ROOT/'runs/X494-replay-001'/f'depth{depth}-reference.npz'
    raw=path.read_bytes()
    if digest(raw)!=PINS[depth-1]: raise ValueError('pin')
    import io
    with np.load(io.BytesIO(raw),allow_pickle=False) as z:
        w=z['weights']; b=float(z['bias'])
    if w.shape!=(D,) or w.dtype!=np.float64 or not np.isfinite(w).all() or not np.isfinite(b):
        raise ValueError('head')
    return raw,w,b

def transform(m):
    i=np.arange(D)
    return (m['a']*i+m['b'])%D, np.exp2(((i+m['scale_revision'])%5)-2), ((i+3*m['shift_revision'])%7-3)/64

def compile_head(w,b,p,s,t):
    v=np.empty_like(w);v[p]=w*s
    if len(set(p.tolist()))!=D or not np.array_equal(v[p],w*s):
        raise ValueError('mapping')
    return v, float(b+np.dot(w,t))

def validate(y):
    if (y.shape!=(D,) or y.dtype!=np.float64 or not np.isfinite(y).all()
            or np.any(abs(y)>1/16) or np.any(y*256!=np.trunc(y*256))):
        raise ValueError('vector')

def release(score):
    return None if abs(score)<=1e-8 else int(score>0)

def vectors(r,w,b,p,s,t):
    rng=random.Random(56501+r)
    normal=[np.array([rng.randint(-16,16) for _ in range(D)],dtype=np.float64)/256 for _ in range(256)]
    v,c=compile_head(w,b,p,s,t)
    j=int(np.argmax(abs(v)))
    extra=[]
    for y in normal[:16]:
        z=y.copy()
        target=round((z[j]-(np.dot(v,z)+c)/v[j])*256)
        if -16<=target<=16: z[j]=target/256
        extra.append(z)
    return normal+extra

def reject(fn):
    try: fn()
    except ValueError: return 1
    return 0

def controls(depth,r,raw,m,expected,y):
    tests=[]
    for key,val in [('epoch', (r+1)%4),('depth',3-depth),('kind','nonaffine'),('shift_revision',r+1)]:
        bad=dict(m,**{key:val})
        tests.append(lambda bad=bad:require_contract(bad,digest(canon(bad)),depth,r,raw))
    bad=dict(m,a=m['a']+2)
    tests.append(lambda:require_contract(bad,expected,depth,r,raw))
    corrupt=raw[:-1]+bytes([raw[-1]^1])
    tests.append(lambda:require_contract(dict(m,head=digest(corrupt)),digest(canon(dict(m,head=digest(corrupt)))),depth,r,corrupt))
    for val in (1.,1/257,float('nan')):
        z=y.copy();z[0]=val
        tests.append(lambda z=z:validate(z))
    tests.append(lambda:validate(y[:-1]))
    return sum(reject(fn) for fn in tests),len(tests)

def main(order,out):
    rows=[];total={k:0. for k in ('explicit','fused')};construction={k:0. for k in total}
    counts=[]; prep=time.process_time()
    # Shared input construction and negative controls are not included in either arm.
    cases=[]
    for depth in (1,2):
        raw,w,b=load_head(depth)
        for r in range(4):
            m=manifest(depth,r);expected=digest(canon(m));p,s,t=transform(m)
            ys=vectors(r,w,b,p,s,t)
            counts.append(controls(depth,r,raw,m,expected,ys[0]))
            cases.append((depth,r,m,expected,ys))
    setup=time.process_time()-prep
    if order=='reverse': cases.reverse()
    results={}
    for arm in (('explicit','fused') if order=='forward' else ('fused','explicit')):
        start=time.process_time()
        for depth,r,m,expected,ys in cases:
            c=time.process_time()
            raw,w,b=load_head(depth)
            require_contract(m,expected,depth,r,raw)
            p,s,t=transform(m)
            if arm=='fused': v,intercept=compile_head(w,b,p,s,t)
            construction[arm]+=time.process_time()-c
            for j in (range(len(ys)) if order=='forward' else reversed(range(len(ys)))):
                y=ys[j];validate(y)
                score=float(np.dot(w,y[p]*s+t)+b if arm=='explicit' else np.dot(v,y)+intercept)
                results.setdefault((depth,r,j),{})[arm]=[score,release(score)]
        total[arm]=time.process_time()-start
    for depth,r,m,expected,ys in cases:
        raw,w,b=load_head(depth)
        for j,y in enumerate(ys):
            rows.append(dict(depth=depth,revision=r,index=j,coordinates=(y*256).astype(int).tolist() if j>=256 else None,
                             vector_hash=digest(y.astype('<f8').tobytes()), stale=release(float(np.dot(w,y)+b)),**results[depth,r,j]))
    rows.sort(key=lambda row:(row['depth'],row['revision'],row['index']))
    Path(out).write_text(json.dumps(dict(rows=rows,controls=counts,cpu=total,construction_cpu=construction,
                   shared_setup_cpu=setup,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,numpy=np.__version__)))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('order',choices=['forward','reverse']);ap.add_argument('out')
    a=ap.parse_args();main(a.order,a.out)
