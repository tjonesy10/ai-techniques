import json, sys, time
import numpy as np

S,A,H,D=12,3,8,4
GAMMA=.9
SOURCE=np.array([[1,0,0,-.15],[0,1,0,-.15],[0,0,1,-.15],[1,1,1,-1.]])
GOAL=np.array([[1,.7,0,-.15],[0,1,.7,-.15],[.7,0,1,-.15],[1,-.5,.5,-.3],[-.5,1,.5,-.3],[.5,-.5,1,-.3],[1,1,0,-.8],[0,1,1,-.8]])
FEATURE=np.broadcast_to(np.eye(3)[np.arange(S)%3],(S,A,S,3))
FEATURE=np.concatenate([FEATURE,np.broadcast_to(np.arange(A)[None,:,None,None]/2,(S,A,S,1))],axis=-1)

def model(seed):
    rng=np.random.default_rng(seed)
    p=np.zeros((S,A,S))
    for s in range(S):
        for a in range(A):
            i,j=rng.choice(S,2,replace=False)
            p[s,a,i],p[s,a,j]=.7,.3
    rng=np.random.default_rng(seed+10000)
    counts=np.array([[np.bincount(rng.choice(S,32,p=p[s,a]),minlength=S) for a in range(A)] for s in range(S)])
    drift=p.copy()
    drift[::2,0]=p[::2,2]
    drift[::2,2]=p[::2,0]
    return p,counts,drift

def solve(p,w,policy=None):
    r=np.sum(p*(FEATURE@w),axis=-1)
    v=np.zeros(S)
    pol=np.empty((H,S),dtype=int)
    q=np.empty((H,S,A))
    for t in reversed(range(H)):
        q[t]=r+GAMMA*(p@v)
        pol[t]=q[t].argmax(axis=1) if policy is None else policy[t]
        v=q[t,np.arange(S),pol[t]]
    return pol,q,v

def sf(p,policy):
    f=np.einsum("san,sand->sad",p,FEATURE)
    v=np.zeros((S,D)); q=np.empty((H,S,A,D))
    for t in reversed(range(H)):
        q[t]=f+GAMMA*np.einsum("san,nd->sad",p,v)
        v=q[t,np.arange(S),policy[t]]
    return q

def evaluate(p,w,pol):
    if pol.ndim==2: return solve(p,w,pol)[2]
    return np.array([solve(p,w,pol[i])[2][i] for i in range(S)])

def random_value(p,w):
    v=np.zeros(S);r=np.sum(p*(FEATURE@w),axis=-1)
    for _ in range(H):v=(r+GAMMA*(p@v)).mean(1)
    return v

def run():
    rows=[];timing=[]
    for seed in range(950,958):
        p,counts,drift=model(seed);e=counts/32
        start=time.perf_counter()
        source=np.array([solve(e,w)[0] for w in SOURCE])
        psi=np.array([sf(e,pol) for pol in source])
        prep=time.perf_counter()-start
        for g,w in enumerate(GOAL):
            start=time.perf_counter()
            q=psi@w
            gpi=q.max(0).argmax(2)
            sf_time=time.perf_counter()-start
            nearest=source[((SOURCE-w)**2).sum(1).argmin()]
            sr=np.array([q[i,0,np.arange(S),source[i,0]] for i in range(len(source))])
            best=source[sr.argmax(0)]
            start=time.perf_counter();plan=solve(e,w)[0];plan_time=time.perf_counter()-start
            stable_oracle=solve(p,w)[0];drift_oracle=solve(drift,w)[0]
            policies=dict(nearest=nearest,best=best,gpi=gpi,planner=plan,stable_oracle=stable_oracle,drift_oracle=drift_oracle)
            rows.append(dict(seed=seed,goal=g,weights=w.tolist(),counts=counts.tolist(),source=source.tolist(),policies={k:v.tolist() for k,v in policies.items()},
                scores={k:{a:evaluate(m,w,v).tolist() for a,v in policies.items()}|{"random":random_value(m,w).tolist()} for k,m in [("stable",p),("drift",drift)]}))
            timing.append([prep if g==0 else 0,sf_time,plan_time])
    return dict(rows=rows,transitions=8*S*A*32,payload=dict(sf=4*H*S*A*D*8,source=4*H*S*8,model=S*A*S*8)),timing

if __name__=="__main__":
    receipt,timing=run()
    with open(sys.argv[1],"w") as f:json.dump(receipt,f,sort_keys=True,separators=(",",":"))
    with open(sys.argv[2],"w") as f:json.dump(timing,f)
