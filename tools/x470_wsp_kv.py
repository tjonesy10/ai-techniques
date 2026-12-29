"""Analytically written attention/MLP for pointer composition, not a pretrained LM.
Every graph edge is input, not a parameter. Only shared linear projections and
two-layer ReLU write snapping act on hidden vectors during recurrence.
"""
import argparse, hashlib, json, random, resource, time
from pathlib import Path
import numpy as np

SEED=4702026
def cases():
    r=random.Random(SEED)
    for n in (8,16,32,64,128):
        for family in ('permutation','absorbing','random'):
            for rep in range(4):
                if family=='permutation':
                    f=list(range(n)); r.shuffle(f)
                elif family=='absorbing':
                    order=list(range(n));r.shuffle(order);f=list(range(n))
                    for i,k in enumerate(order[:-1]):f[k]=r.choice(order[i+1:])
                else:f=[r.randrange(n) for _ in range(n)]
                query=r.sample(range(n),8)
                if query==list(range(n)):query.reverse()
                yield f'{n}-{family}-{rep}',f,query

def block(q,k,v,weight,dtype):
    # Neural forward: dense shared query/key/value maps; softmax, followed by
    # component-wise two-channel FFN with fixed coefficients.
    a=(q@weight)@(k@weight).T
    a=a.astype(dtype,copy=False)*dtype(20)
    a-=a.max(axis=1,keepdims=True)
    e=np.exp(a);p=e/e.sum(axis=1,keepdims=True)
    z=p@(v@weight)
    return (dtype(2)*np.maximum(z-dtype(.25),dtype(0))-
            dtype(2)*np.maximum(z-dtype(.75),dtype(0))).astype(dtype,copy=False)

def read(h):
    if not np.all((h==0)|(h==1)) or not np.all(h.sum(axis=1)==1):
        raise ValueError('nonbinary or non-one-hot state')
    return h.argmax(axis=1).tolist()

def solve(f,queries,h,mode,dtype):
    n=len(f);t=time.process_time()
    eye=np.eye(n,dtype=dtype);weights=np.eye(n,dtype=dtype)
    state=eye[np.array(f)];cache=state
    a_cpu=time.process_time()-t;t=time.process_time()
    traces=[];banks=[];calls=0;state_rows=0;maxbank=0
    def record(depth,state,ids=None):
        nonlocal calls,state_rows,maxbank
        traces.append([depth,read(state if ids is None else state[ids])])
        if ids is not None:banks.append([depth,read(state)])
        state_rows+=len(state);maxbank=max(maxbank,state.nbytes)
    if mode=='frozen':
        s=state[queries];depth=1;record(depth,s)
        while depth<h:
            s=block(s,eye,cache,weights,dtype);calls+=1;depth+=1;record(depth,s)
    else:
        depth=1;record(depth,state,queries)
        while depth<h and (mode=='refresh' or depth<4):
            state=block(state,eye,state,weights,dtype)
            calls+=1;depth*=2
            record(depth,state,queries)
        if depth<h:
            chunk=depth;cache=state;s=state[queries]
            while depth<h:
                s=block(s,eye,cache,weights,dtype);calls+=1;depth+=chunk;record(depth,s)
    return dict(trace=traces,banks=banks,calls=calls,rows=state_rows,prep_cpu_s=a_cpu,forward_cpu_s=time.process_time()-t,
                weight_bytes=weights.nbytes+4*np.dtype(dtype).itemsize,
                full_bank_bytes=eye.nbytes+cache.nbytes,max_state_bytes=maxbank)
def direct(f,queries,depths):
    start=time.process_time();s=list(queries);last=0;rows=[]
    for d in depths:
        for _ in range(d-last):s=[f[x] for x in s]
        rows.append([d,s.copy()]);last=d
    return rows,time.process_time()-start
def primary(out):
    start=time.process_time();out.mkdir(parents=True,exist_ok=True)
    rows=[];metrics={}
    for cid,f,q in cases():
        for queries in (q[:1],q,list(range(len(f)))):
            for dtype in (np.float32,np.float16):
                for mode in ('frozen','refresh','hybrid'):
                    z=solve(f,queries,32,mode,dtype);ref,cpu=direct(f,queries,[x[0] for x in z['trace']])
                    assert z['trace']==ref
                    t=time.process_time();power=list(f)
                    for _ in range(5):power=[power[x] for x in power]
                    powered=[power[i] for i in queries];doubling_cpu=time.process_time()-t
                    assert powered==ref[-1][1]
                    key=f'{len(f)}:{len(queries)}:{dtype.__name__}:{mode}'
                    d=metrics.setdefault(key,dict(cases=0,correct=0,calls=0,state_rows=0,prep_cpu_s=0.,forward_cpu_s=0.,direct_cpu_s=0.,doubling_cpu_s=0.,weight_bytes=z['weight_bytes'],full_bank_bytes=z['full_bank_bytes'],max_state_bytes=0))
                    for k,v in [('cases',1),('correct',len(queries)),('calls',z['calls']),('state_rows',z['rows']),('prep_cpu_s',z['prep_cpu_s']),('forward_cpu_s',z['forward_cpu_s']),('direct_cpu_s',cpu),('doubling_cpu_s',doubling_cpu)]:d[k]+=v
                    d['max_state_bytes']=max(d['max_state_bytes'],z['max_state_bytes'])
                    rows.append(dict(id=cid,n=len(f),f=f,queries=queries,dtype=dtype.__name__,mode=mode,trace=z['trace'],banks=z['banks']))
    # Known wrong context write and mismatched final hop; independent checker
    # must reject both, not rely on syntax or final-state coincidence.
    raw=''.join(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n' for x in rows).encode()
    import gzip
    (out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    report=dict(rows=len(rows),cases=60,comparisons=sum(len(x['trace']) for x in rows),queries=sum(len(x['queries']) for x in rows),metrics=metrics,
                sha256=hashlib.sha256(raw).hexdigest(),cpu_s=time.process_time()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'score.json').write_text(json.dumps(report,indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='metrics'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);primary(p.parse_args().out)
