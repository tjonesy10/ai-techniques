"""Authored recurrent attention with compact signed addresses and bounded score tiles."""
import argparse, gzip, hashlib, json, random, resource, time
from pathlib import Path
import numpy as np

def cases():
    r=random.Random(4712026)
    for n in (8,64,512,1024):
        for family in ('permutation','absorbing','random'):
            for rep in range(2):
                f=list(range(n))
                if family=='permutation':r.shuffle(f)
                elif family=='absorbing':
                    order=list(range(n));r.shuffle(order)
                    for i,k in enumerate(order[:-1]):f[k]=r.choice(order[i+1:])
                else:f=[r.randrange(n) for _ in range(n)]
                yield f'{n}-{family}-{rep}',f,r.sample(range(n),8)

def signed(n,d,dtype):
    return (2*((np.arange(n)[:,None]>>np.arange(d))&1)-1).astype(dtype)

def check_codes(keys):
    if len(np.unique(keys,axis=0))!=len(keys):raise ValueError('aliased keys')

def digest(ids):
    return hashlib.sha256(np.asarray(ids,dtype='<u4').tobytes()).hexdigest()

def read(h,kind):
    if kind=='onehot':
        assert np.all((h==0)|(h==1)) and np.all(h.sum(axis=1)==1)
        return h.argmax(axis=1)
    assert np.all((h==1)|(h==-1))
    return ((h>0).astype(np.int64) @ (1<<np.arange(h.shape[1])))

def block(q,k,v,w,tile,kind):
    dtype=q.dtype.type
    k=k@w;v=v@w
    out=np.empty_like(q);margin=1.;workspace=0
    for start in range(0,len(q),tile):
        a=(q[start:start+tile]@w)@k.T
        workspace=max(workspace,a.nbytes)
        a*=dtype(20 if kind=='onehot' else 8)
        a-=a.max(axis=1,keepdims=True)
        np.exp(a,out=a);a/=a.sum(axis=1,keepdims=True)
        z=a@v
        if kind=='onehot':
            h=dtype(2)*(np.maximum(z-dtype(.25),0)-np.maximum(z-dtype(.75),0))
            m=1-float(np.max(np.abs(z-h)))
        else:
            m=float(np.min(np.abs(z)))
            h=dtype(2)*(np.maximum(z+dtype(.5),0)-np.maximum(z-dtype(.5),0))-dtype(1)
        margin=min(margin,m);out[start:start+tile]=h
    return out,margin,workspace

def solve(f,queries,mode,variant):
    n=len(f);kind='onehot' if variant.startswith('onehot') else 'signed'
    dtype=np.float16 if '16' in variant else np.float32
    t=time.process_time()
    keys=np.eye(n,dtype=dtype) if kind=='onehot' else signed(n,(n-1).bit_length(),dtype)
    check_codes(keys)
    w=np.eye(keys.shape[1],dtype=dtype)
    cache=keys[np.array(f)];state=cache
    tile=n if variant.endswith('full') else 32
    prep=time.process_time()-t
    forward=readback=0.;margin=1.;workspace=0;calls=0;max_state=0;rows=0
    trace=[];banks=[]
    def record(depth,state,all_bank=False):
        nonlocal readback,max_state,rows
        t=time.process_time();ids=read(state,kind);assert np.all(ids<n)
        trace.append([depth,digest(ids[queries] if all_bank else ids)])
        if all_bank:banks.append([depth,digest(ids)])
        readback+=time.process_time()-t;max_state=max(max_state,state.nbytes);rows+=len(state)
    def step(s,bank):
        nonlocal forward,margin,workspace,calls
        t=time.process_time();h,m,b=block(s,keys,bank,w,tile,kind)
        forward+=time.process_time()-t;margin=min(margin,m);workspace=max(workspace,b);calls+=1
        return h
    depth=1
    if mode=='frozen':
        s=state[queries];record(depth,s)
        while depth<32:s=step(s,cache);depth+=1;record(depth,s)
    else:
        record(depth,state,True)
        while depth<32 and (mode=='refresh' or depth<4):
            state=step(state,state);depth*=2;record(depth,state,True)
        if depth<32:
            cache=state;s=state[queries];stride=depth
            while depth<32:s=step(s,cache);depth+=stride;record(depth,s)
    return dict(trace=trace,banks=banks,calls=calls,rows=rows,margin=margin,workspace=workspace,
                prep=prep,forward=forward,readback=readback,weights=w.nbytes+4*keys.itemsize,
                bank=2*keys.nbytes,state=max_state,width=keys.shape[1])

def baselines(f,q,depths):
    t=time.process_time();ids=q.copy();prev=0;trace=[]
    for depth in depths:
        for _ in range(depth-prev):ids=[f[i] for i in ids]
        trace.append([depth,digest(ids)]);prev=depth
    a=time.process_time()-t;t=time.process_time();p=f.copy()
    for _ in range(5):p=[p[i] for i in p]
    end=digest([p[i] for i in q]);b=time.process_time()-t
    assert end==trace[-1][1]
    return trace,a,b

def collision():
    k=signed(8,2,np.float32);rejected=False
    try:check_codes(k)
    except ValueError:rejected=True
    v=np.concatenate([-np.ones((4,2),np.float32),np.ones((4,2),np.float32)])
    h,m,_=block(k[[0,4]],k,v,np.eye(2,dtype=np.float32),8,'signed')
    return dict(rejected=rejected,alias_equal=bool(np.array_equal(h[0],h[1])),margin=m,
                invalid_signed=bool(np.any((h!=1)&(h!=-1))))

def main(out):
    start=time.process_time();out.mkdir(parents=True,exist_ok=True);metrics={};receipts=[]
    for cid,f,q in cases():
        n=len(f);variants=['bits32-full','bits32-tile']+(['bits16-tile','onehot32-tile'] if n<=64 else [])
        for cohort,queries in [('one',q[:1]),('eight',q),('all',list(range(n)))]:
            for mode in ('frozen','hybrid','refresh'):
                for variant in variants:
                    z=solve(f,queries,mode,variant)
                    ref,a,b=baselines(f,queries,[p[0] for p in z['trace']]);assert ref==z['trace']
                    k=f'{n}:{cohort}:{mode}:{variant}'
                    d=metrics.setdefault(k,dict(cases=0,prep=0.,forward=0.,readback=0.,direct=0.,doubling=0.,
                        margin=1.,bank=z['bank'],weights=z['weights'],width=z['width'],workspace=0,state=0,calls=0))
                    d['cases']+=1
                    for key in ('prep','forward','readback','calls'):d[key]+=z[key]
                    d['direct']+=a;d['doubling']+=b
                    d['margin']=min(d['margin'],z['margin'])
                    for key in ('workspace','state'):d[key]=max(d[key],z[key])
                    receipts.append(dict(id=cid,n=n,f=f,q=queries,cohort=cohort,mode=mode,variant=variant,
                                         trace=z['trace'],banks=z['banks'],calls=z['calls']))
    raw=''.join(json.dumps(x,sort_keys=True,separators=(',',':'))+'\n' for x in receipts).encode()
    (out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    report=dict(rows=len(receipts),cases=24,terminal_predictions=sum(len(x['q']) for x in receipts),
                query_panels=sum(len(x['trace']) for x in receipts),bank_panels=sum(len(x['banks']) for x in receipts),
                metrics=metrics,collision=collision(),sha256=hashlib.sha256(raw).hexdigest(),
                cpu_s=time.process_time()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'score.json').write_text(json.dumps(report,indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='metrics'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);main(p.parse_args().out)
