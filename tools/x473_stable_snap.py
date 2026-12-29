"""X473: stable signed snap; preserve X471 artifact and strict readback."""
import argparse,collections,copy,gzip,hashlib,json,random,resource,statistics,time
from pathlib import Path
import numpy as np
from tools.x471_compact_address import signed,check_codes,digest,read,cases as old_cases
from tools.audit_x471_compact_address import verify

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
            h=dtype(2)*np.clip(z+dtype(.5),dtype(0),dtype(1))-dtype(1)
        margin=min(margin,m);out[start:start+tile]=h
    return out,margin,workspace

def solve(f,queries,mode,variant):
    n=len(f);kind='onehot' if variant.startswith('onehot') else 'signed'
    dtype=np.float16 if '16' in variant else np.float32
    t=time.process_time_ns();wall=time.perf_counter_ns()
    keys=np.eye(n,dtype=dtype) if kind=='onehot' else signed(n,(n-1).bit_length(),dtype)
    check_codes(keys)
    w=np.eye(keys.shape[1],dtype=dtype)
    cache=keys[np.array(f)];state=cache
    tile=n if variant.endswith('full') else 32
    prep=(time.process_time_ns()-t)/1e9;prep_wall=(time.perf_counter_ns()-wall)/1e9
    forward=readback=forward_wall=readback_wall=0.;margin=1.;workspace=0;calls=0;max_state=0;rows=0
    trace=[];banks=[]
    def record(depth,state,all_bank=False):
        nonlocal readback,readback_wall,max_state,rows
        t=time.process_time_ns();wall=time.perf_counter_ns();ids=read(state,kind);assert np.all(ids<n)
        trace.append([depth,digest(ids[queries] if all_bank else ids)])
        if all_bank:banks.append([depth,digest(ids)])
        readback+=(time.process_time_ns()-t)/1e9;readback_wall+=(time.perf_counter_ns()-wall)/1e9;max_state=max(max_state,state.nbytes);rows+=len(state)
    def step(s,bank):
        nonlocal forward,forward_wall,margin,workspace,calls
        t=time.process_time_ns();wall=time.perf_counter_ns();h,m,b=block(s,keys,bank,w,tile,kind)
        forward+=(time.process_time_ns()-t)/1e9;forward_wall+=(time.perf_counter_ns()-wall)/1e9;margin=min(margin,m);workspace=max(workspace,b);calls+=1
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
                prep=prep,forward=forward,readback=readback,prep_wall=prep_wall,forward_wall=forward_wall,readback_wall=readback_wall,weights=w.nbytes+4*keys.itemsize,
                bank=2*keys.nbytes,state=max_state,width=keys.shape[1])

def cases():
    r=random.Random(4732026)
    for n in (16,128,768,1536):
        for family in ('permutation','absorbing','random'):
            for rep in range(2):
                f=list(range(n))
                if family=='permutation':r.shuffle(f)
                elif family=='absorbing':
                    order=list(range(n));r.shuffle(order)
                    for i,k in enumerate(order[:-1]):f[k]=r.choice(order[i+1:])
                else:f=[r.randrange(n) for _ in range(n)]
                yield f'{n}-{family}-{rep}',f,r.sample(range(n),8)

def expected_depths(mode):
    return {'frozen':list(range(1,33)),'hybrid':[1,2,4,8,12,16,20,24,28,32],'refresh':[1,2,4,8,16,32]}[mode]

def exact(f,q,mode,lifting):
    n=len(f);ds=expected_depths(mode);bs={'frozen':[],'hybrid':[1,2,4],'refresh':ds}[mode]
    trace=[];banks=[];f=np.asarray(f,dtype=np.int64);q=np.asarray(q,dtype=np.int64)
    if lifting:
        powers=[f]
        for _ in range(5):powers.append(powers[-1][powers[-1]])
        for k in ds:
            ix=np.arange(n) if k in bs else q
            for bit,p in enumerate(powers):
                if k&(1<<bit):ix=p[ix]
            if k in bs:banks.append([k,digest(ix)]);ix=ix[q]
            trace.append([k,digest(ix)])
    else:
        ix=np.arange(n);queries=q.copy();previous=0
        for k in ds:
            for _ in range(k-previous):
                if k in bs:ix=f[ix]
                queries=f[queries]
            if k in bs:banks.append([k,digest(ix)])
            trace.append([k,digest(queries)]);previous=k
    return trace,banks

def baseline(f,q,mode,lifting):
    costs=[];walls=[]
    for _ in range(3):
        t=time.process_time_ns();w=time.perf_counter_ns()
        result=exact(f,q,mode,lifting)
        costs.append((time.process_time_ns()-t)/1e9);walls.append((time.perf_counter_ns()-w)/1e9)
    return result,statistics.median(costs),statistics.median(walls)

def controls():
    ans={}
    for dtype in (np.float32,np.float16):
        z=np.asarray([-.9999999,-.50000006,-.5,.5,.50000006,.9999999,1.0000001],dtype=dtype)
        a=dtype(2)*np.clip(z+dtype(.5),dtype(0),dtype(1))-dtype(1)
        old=dtype(2)*(np.maximum(z+dtype(.5),0)-np.maximum(z-dtype(.5),0))-dtype(1)
        ans[str(dtype)]=dict(exact=bool(np.array_equal(a,np.sign(z))),old_exact=bool(np.array_equal(old,np.sign(z))))
    k=signed(8,2,np.float32);rejected=False
    try:check_codes(k)
    except ValueError:rejected=True
    v=np.concatenate([-np.ones((4,2),np.float32),np.ones((4,2),np.float32)])
    h,m,_=block(k[[0,4]],k,v,np.eye(2,dtype=np.float32),8,'signed')
    return dict(endpoints=ans,collision_rejected=rejected,alias_equal=bool(np.array_equal(h[0],h[1])),invalid_signed=bool(np.any((h!=1)&(h!=-1))),margin=m)

def collect(out,retrospective):
    start=time.process_time();out.mkdir(exist_ok=True,parents=True);rows=[];metrics={}
    for cid,f,q in (old_cases() if retrospective else cases()):
        n=len(f)
        if retrospective:vs=['bits32-full','bits32-tile']+(['bits16-tile','onehot32-tile'] if n<=64 else [])
        else:vs=['bits32-full','bits32-tile','bits16-tile']+(['onehot32-tile'] if n<=128 else [])
        for cohort,queries in [('one',q[:1]),('eight',q),('all',list(range(n)))]:
            for mode in ('frozen','hybrid','refresh'):
                ref,a,aw=baseline(f,queries,mode,False);lift,b,bw=baseline(f,queries,mode,True);assert ref==lift
                for variant in vs:
                    k=f'{n}:{cohort}:{mode}:{variant}'
                    d=metrics.setdefault(k,dict(attempts=0,accepted=0,failed=0,failed_cpu=0.,total_cpu=0.,wall=0.,prep=0.,forward=0.,readback=0.,prep_wall=0.,forward_wall=0.,readback_wall=0.,direct=0.,direct_wall=0.,doubling=0.,doubling_wall=0.,margin=1.,workspace=0))
                    row=dict(id=cid,n=n,f=f,q=queries,cohort=cohort,mode=mode,variant=variant)
                    d['attempts']+=1
                    t=time.process_time_ns();w=time.perf_counter_ns()
                    try:z=solve(f,queries,mode,variant);assert (z['trace'],z['banks'])==ref
                    except AssertionError:
                        d['failed']+=1;d['failed_cpu']+=(time.process_time_ns()-t)/1e9;rows.append(dict(**row,status='strict_or_trace_failure'));continue
                    d['total_cpu']+=(time.process_time_ns()-t)/1e9;d['wall']+=(time.perf_counter_ns()-w)/1e9
                    row.update(status='exact',trace=z['trace'],banks=z['banks'],calls=z['calls'])
                    verify(row);rows.append(row);d['accepted']+=1
                    for x in ('prep','forward','readback','prep_wall','forward_wall','readback_wall'):d[x]+=z[x]
                    d['direct']+=a;d['direct_wall']+=aw;d['doubling']+=b;d['doubling_wall']+=bw;d['margin']=min(d['margin'],z['margin'])
                    for x in ('workspace','state','weights','bank','width'):d[x]=max(d.get(x,0),z[x])
    raw=''.join(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n' for r in rows).encode()
    (out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0));accepted=[r for r in rows if r['status']=='exact']
    score=dict(rows=len(rows),exact=len(accepted),failed=len(rows)-len(accepted),query_panels=sum(len(r['trace']) for r in accepted),bank_panels=sum(len(r['banks']) for r in accepted),terminal_predictions=sum(len(r['q']) for r in accepted),metrics=metrics,controls=controls(),sha256=hashlib.sha256(raw).hexdigest(),cpu_s=time.process_time()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'score.json').write_text(json.dumps(score,indent=2)+'\n');print({k:v for k,v in score.items() if k!='metrics'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--retrospective',action='store_true');a=p.parse_args();collect(a.out,a.retrospective)
