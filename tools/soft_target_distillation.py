"""X93 frozen soft-target comparison on UCI Letter Recognition."""
import hashlib,json,time,sys
from pathlib import Path
import numpy as np
SHA="2b89f3602cf768d3c8355267d2f13f2417809e101fc2b5ceee10db19a60de6e2"

def read(path):
    raw=Path(path).read_bytes(); assert hashlib.sha256(raw).hexdigest()==SHA
    lines=[r.split(",") for r in raw.decode().splitlines()]
    y=np.array([ord(r[0])-65 for r in lines]); xx=np.array([[int(v) for v in r[1:]] for r in lines])
    test=np.array([int(hashlib.sha256(",".join(map(str,r)).encode()).hexdigest()[:8],16)%5==0 for r in xx])
    assert xx.shape==(20000,16) and y.min()==0 and y.max()==25 and xx.min()>=0 and xx.max()<=15
    masked=xx[test].copy(); ids=np.flatnonzero(test); masked[np.arange(len(ids)),ids%16]=7; masked[np.arange(len(ids)),(ids%16+7)%16]=7
    norm=lambda a:(a.astype(np.float32)-7)/4
    return norm(xx[~test]),y[~test],norm(xx[test]),norm(masked),ids

def init(dims,seed,dtype=np.float32):
    rng=np.random.default_rng(seed); params=[]
    for a,b in zip(dims,dims[1:]):
        lim=np.sqrt(6/(a+b));params.extend([rng.uniform(-lim,lim,(a,b)).astype(dtype),np.zeros(b,dtype=dtype)])
    return params
def forward(x,p):
    acts=[x]
    for i in range(0,len(p),2):
        z=acts[-1]@p[i]+p[i+1]
        acts.append(np.maximum(z,0) if i+2<len(p) else z)
    return acts
def soft(z):
    ex=np.exp(z-z.max(axis=1,keepdims=True));return ex/ex.sum(axis=1,keepdims=True)
def lossgrad(x,y,p,teacher=None,mode="hard"):
    a=forward(x,p);z=a[-1]; prob=soft(z)
    target=y*.9+.1/y.shape[1] if mode=="smooth" else y
    g=prob-target
    if mode=="distill":
        g=.5*g+.5*3*(soft(z/3)-teacher)
    g/=len(x);out=[]
    for k in reversed(range(len(p)//2)):
        out[0:0]=[a[k].T@g,g.sum(axis=0)]
        if k:g=(g@p[2*k].T)*(a[k]>0)
    return out
def check_gradient():
    rng=np.random.default_rng(10);x=rng.normal(size=(5,4));y=np.eye(3)[[0,1,2,0,1]]
    p=init([4,5,3],11,np.float64);t=soft(rng.normal(size=(5,3))/3)
    def loss():
        z=forward(x,p)[-1]
        return -.5*np.sum(y*np.log(soft(z)))/len(x)-.5*9*np.sum(t*np.log(soft(z/3)))/len(x)
    g=lossgrad(x,y,p,t,"distill");err=0;n=0
    for a,b in zip(p,g):
        for index in np.ndindex(a.shape):
            before=a[index];a[index]=before+1e-5;hi=loss();a[index]=before-1e-5;lo=loss();a[index]=before
            err=max(err,abs((hi-lo)/2e-5-b[index]));n+=1
    assert err<1e-7
    return dict(entries=n,max_error=err)
def fit(x,y,dims,seed,mode,teacher=None):
    p=init(dims,seed);rng=np.random.default_rng(seed+10000);m=[np.zeros_like(a) for a in p];v=[np.zeros_like(a) for a in p];step=0
    for epoch in range(60):
        order=rng.permutation(len(x))
        for i in range(0,len(x),256):
            ix=order[i:i+256];g=lossgrad(x[ix],y[ix],p,None if teacher is None else teacher[ix],mode)
            step+=1
            for j in range(len(p)):
                m[j]=.9*m[j]+.1*g[j];v[j]=.999*v[j]+.001*g[j]**2
                p[j]-=.003*(m[j]/(1-.9**step))/(np.sqrt(v[j]/(1-.999**step))+1e-8)
    return p
def hashp(p):
    return hashlib.sha256(b"".join(a.tobytes() for a in p)).hexdigest()
def main(path,dest):
    folder=Path(dest);folder.mkdir(exist_ok=True)
    grad=check_gradient();x,y,a,b,ids=read(path);yone=np.eye(26,dtype=np.float32)[y]
    rows=[];timing=[];weights={}
    def evaluate(seed,name,p,fit_time,target_time=0):
        pred=[];times=[]
        for test in (a,b):
            elapsed=[]
            for _ in range(3):
                t=time.perf_counter()
                result=np.argmax(-((test[:,None,:]-p[0][None,:,:])**2).sum(axis=2),axis=1) if name=="centroid" else np.argmax(forward(test,p)[-1],axis=1)
                elapsed.append(time.perf_counter()-t)
            pred.append(result.tolist());times.append(float(np.median(elapsed)))
        row=dict(seed=seed,model=name,weights_sha=hashp(p),bytes=sum(z.nbytes for z in p),clean=pred[0],masked=pred[1])
        rows.append(row);timing.append(dict(seed=seed,model=name,fit=fit_time,targets=target_time,clean=times[0],masked=times[1]))
        for i,w in enumerate(p): weights[f"{seed}_{name}_{i}"]=w
    t=time.perf_counter();centroid=[np.stack([x[y==i].mean(axis=0) for i in range(26)])];evaluate(0,"centroid",centroid,time.perf_counter()-t)
    for seed in range(930,934):
        t=time.perf_counter();teacher=fit(x,yone,[16,128,128,26],seed,"hard");dt=time.perf_counter()-t
        t=time.perf_counter();targets=soft(forward(x,teacher)[-1]/3);target_time=time.perf_counter()-t
        evaluate(seed,"teacher",teacher,dt,target_time)
        for model,dim,mode in [("linear",[16,26],"hard"),("hard",[16,32,26],"hard"),("smooth",[16,32,26],"smooth"),("distill",[16,32,26],"distill")]:
            t=time.perf_counter();p=fit(x,yone,dim,seed,mode,targets if model=="distill" else None);evaluate(seed,model,p,time.perf_counter()-t)
    np.savez(folder/"weights.npz",**weights)
    json.dump(dict(train=len(x),test_ids=ids.tolist(),gradient=grad,rows=rows),open(folder/"predictions.json","w"),separators=(",",":"))
    json.dump(timing,open(folder/"timing.json","w"),indent=2)
if __name__=="__main__":main(*sys.argv[1:])
