"""Actual CPU rowwise AdamW, delayed analytically equivalent zero-gradient updates."""
import argparse, hashlib, json, pathlib, resource, sys, time
import numpy as np
STEPS=192;WIDTH=32;LR=.003;WD=.01;B1=.9;B2=.999;EPS=1e-8;DECAY=1-LR*WD
STRATA={'small32':(8192,32,False),'large32':(32768,32,False),'large128':(32768,128,False),'shift128':(32768,128,True)}
SEEDS=(307,311);ARMS=('dense','lazy','skip')
B1P=B1**np.arange(STEPS+1,dtype=np.float64);B2P=B2**np.arange(STEPS+1,dtype=np.float64);DP=DECAY**np.arange(STEPS+1,dtype=np.float64)
def digest(*arr):
    h=hashlib.sha256()
    for a in arr:h.update(a.tobytes(order='C'))
    return h.hexdigest()
def inputs(stratum,seed):
    R,K,shift=STRATA[stratum];rng=np.random.default_rng(seed+1000*list(STRATA).index(stratum))
    p0=rng.normal(0,.1,(R,WIDTH));ids=[];targets=[]
    for t in range(STEPS):
        if shift:
            hot=np.arange(0 if t<STEPS//2 else 1024,1024 if t<STEPS//2 else 2048)
            cold=np.setdiff1d(np.arange(R),hot,assume_unique=True)
            ii=np.concatenate([rng.choice(hot,96,replace=False),rng.choice(cold,32,replace=False)])
        else:ii=rng.choice(R,K,replace=False)
        ids.append(np.sort(ii));targets.append(rng.normal(0,.2,(K,WIDTH)))
    return p0,np.array(ids),np.array(targets)
def materialize(p,m,v,last,end):
    k=end-last
    if k<=0:return p,m,v
    j=np.arange(1,k+1);s=last+j
    scalar=np.sum(DP[k-j]*B1P[j]/((1-B1P[s])*(np.sqrt(v*B2P[j]/(1-B2P[s]))+EPS)))
    return DP[k]*p-LR*m*scalar,B1P[k]*m,float(B2P[k]*v)
def run(p0,ids,target,arm):
    R=p0.shape[0]; begin=time.perf_counter();p=p0.copy()
    pre=np.empty_like(target);post=np.empty_like(target);losses=np.empty(STEPS)
    if arm=='dense':
        m=np.zeros_like(p);v=np.zeros(R);state=None
    else:state={}
    before=time.perf_counter()
    for t,(ii,tt) in enumerate(zip(ids,target),1):
        if arm=='dense':
            pre[t-1]=p[ii];g=p[ii]-tt
            m*=B1;v*=B2;m[ii]+=(1-B1)*g;v[ii]+=(1-B2)*np.mean(g*g,axis=1)
            p*=DECAY;p-=LR*(m/(1-B1P[t]))/(np.sqrt(v/(1-B2P[t]))[:,None]+EPS)
            post[t-1]=p[ii]
        else:
            for j,i in enumerate(ii):
                i=int(i)
                if i in state:
                    mm,vv,last=state[i]
                    if arm=='lazy' and last<t-1:p[i],mm,vv=materialize(p[i],mm,vv,last,t-1)
                else:
                    mm=np.zeros(WIDTH);vv=0.
                    if arm=='lazy':p[i]*=DP[t-1]
                pre[t-1,j]=p[i];g=p[i]-tt[j]
                mm=B1*mm+(1-B1)*g;vv=float(B2*vv+(1-B2)*np.mean(g*g))
                p[i]=DECAY*p[i]-LR*(mm/(1-B1P[t]))/(np.sqrt(vv/(1-B2P[t]))+EPS)
                state[i]=(mm,vv,t);post[t-1,j]=p[i]
        losses[t-1]=float(np.mean((pre[t-1]-tt)**2))
    step_s=time.perf_counter()-before;flush0=time.perf_counter()
    if arm=='lazy':
        untouched=np.ones(R,dtype=bool);untouched[list(state)]=False;p[untouched]*=DP[STEPS]
        for i,(mm,vv,last) in state.items():
            p[i],mm,vv=materialize(p[i],mm,vv,last,STEPS)
            state[i]=(mm,vv,STEPS)
    flush_s=time.perf_counter()-flush0;active_s=time.perf_counter()-begin
    if arm=='dense':
        payload=m.nbytes+v.nbytes+8;approx=sys.getsizeof(m)+sys.getsizeof(v)+sys.getsizeof(STEPS);states=R
    else:
        payload=sum(mm.nbytes+16 for mm,_,_ in state.values())+8
        approx=sys.getsizeof(state)+sys.getsizeof(STEPS)+sum(sys.getsizeof(i)+sys.getsizeof(tup)+sum(sys.getsizeof(x) for x in tup) for i,tup in state.items());states=len(state)
        m=np.zeros_like(p);v=np.zeros(R)
        for i,(mm,vv,last) in state.items():m[i]=mm;v[i]=vv
    stats=dict(arm=arm,active_s=active_s,step_s=step_s,flush_s=flush_s,payload_bytes=payload,approx_state_bytes=approx,allocated_rows=states,arrays_sha256=digest(p,m,v,pre,post,losses),trace_sha256=digest(p0,ids,target),first_loss=float(losses[0]),last_loss=float(losses[-1]))
    return stats,(p,m,v,pre,post,losses)
def main():
    p=argparse.ArgumentParser();p.add_argument('out',type=pathlib.Path);p.add_argument('--reverse',action='store_true');a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True);st=time.perf_counter();rows=[]
    for s in STRATA:
        for seed in SEEDS:
            p0,ids,targets=inputs(s,seed)
            for arm in reversed(ARMS) if a.reverse else ARMS:
                stats,arr=run(p0,ids,targets,arm);stats.update(stratum=s,seed=seed)
                np.savez(a.out/f'{s}-{seed}-{arm}.npz',p=arr[0],m=arr[1],v=arr[2],pre=arr[3],post=arr[4],losses=arr[5]);rows.append(stats);print(s,seed,arm,round(stats['active_s'],3),stats['payload_bytes'],flush=True)
    (a.out/'timing.json').write_text(json.dumps(dict(rows=rows,total_s=time.perf_counter()-st,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2)+'\n')
if __name__=='__main__':main()
