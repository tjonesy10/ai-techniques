"""X81 fixed-quota contextual bandit specialist selection."""
import numpy as np, hashlib, json, sys, random, bisect,time
from collections import Counter
from pathlib import Path
from sklearn.datasets import load_digits
MIX=("clean","mask");SEEDS=range(410,418)
def sha(s):return hashlib.sha256(s).digest()
def jsha(x):return sha(json.dumps(x,separators=(",",":")).encode()).hex()
def load():
    x,y=load_digits(return_X_y=True);x=x.astype("uint8");y=y.astype("uint8")
    return x,y,sha(x.tobytes()+y.tobytes()).hex()
def split(x):
    rank=sorted(range(len(x)),key=lambda i:sha(f"x81:row:{i}".encode()))
    parts=[];prev=set()
    for sl in (rank[:900],rank[900:1350],rank[1350:]):
        ids=[i for i in sl if x[i].tobytes() not in prev];parts.append(ids)
        prev|={x[i].tobytes() for i in ids}
    return parts
def transform(x,ids,m):
    a=x[ids].copy().reshape(-1,8,8)
    if m=="mask":
        for j,i in enumerate(ids):
            d=sha(f"x81:mask:{i}".encode());r=d[0]%7;c=d[1]%7;a[j,r:r+2,c:c+2]=0
    return a.reshape(-1,64).astype("float64")
def reduced(x):return x.reshape(-1,4,2,4,2).sum(axis=(2,4)).reshape(-1,16)
def weights(x,y,fit):
    a=reduced(transform(x,fit,"clean"))
    return np.stack([a[y[fit]==i].mean(axis=0) for i in range(10)])
def score(x,y,fit,ids,m,w):
    data=transform(x,ids,m);z=reduced(data)
    t=time.process_time();dist=((z[:,None,:]-w[None,:,:])**2).sum(axis=2)
    order=np.argsort(dist,axis=1,kind="stable");cheap=order[:,0];margin=dist[np.arange(len(ids)),order[:,1]]-dist[np.arange(len(ids)),cheap]
    cheap_time=time.process_time()-t
    train=x[fit].astype("float64");t=time.process_time()
    # Rank training ties by original source index, not fit ordering.
    seq=np.argsort(fit);train=train[seq];yt=y[np.array(fit)[seq]]
    rich=[]
    for row in data:
        dd=((train-row)**2).sum(axis=1);nn=np.argsort(dd,kind="stable")[:3]
        rich.append(int(np.bincount(yt[nn],minlength=10).argmax()))
    rich_time=time.process_time()-t
    return [[int(i),int(g),int(c),int(r),float(v)] for i,g,c,r,v in zip(ids,y[ids],cheap,rich,margin)],{"cheap_process_seconds":cheap_time,"rich_process_seconds":rich_time}
def gains(s,n):return [s[i][1]/n[i][1]-s[i][0]/n[i][0] for i in range(4)]
def learn(rows,cuts,method,seed):
    rng=random.Random(seed);n=[[2,2] for _ in range(4)];s=[[1,1] for _ in range(4)]
    left=len(rows)//2;trace=[]
    for k,(i,g,c,r,m) in enumerate(rows):
        b=bisect.bisect_right(cuts,m)
        rem=len(rows)-k
        if method=="full":
            for a,pred in enumerate((c,r)):
                n[b][a]+=1;s[b][a]+=int(pred==g)
            continue
        p=left/rem if method=="uniform" else 0. if left==0 else 1. if left==rem else .85 if s[b][1]/n[b][1]>s[b][0]/n[b][0] else .15
        a=int(rng.random()<p);v=int((r if a else c)==g)
        n[b][a]+=1;s[b][a]+=v;left-=a
        trace.append([i,b,a,v,p])
    if method!="full":assert left==0
    return dict(gains=gains(s,n),counts=n,success=s,log_sha=jsha(trace),reward=sum(a[3] for a in trace),rich=sum(a[2] for a in trace),feedback=2*len(rows) if method=="full" else len(rows))
def fit_phase(out):
    x,y,d=load();fit,learn_ids,test=split(x);w=weights(x,y,fit)
    obj=dict(dataset_sha=d,fit_ids=fit,learn_ids=learn_ids,test_ids=test,centroids=w.tolist(),fits={})
    times={}
    for m in MIX:
        rows,t=score(x,y,fit,learn_ids,m,w);times[m]=t
        ms=sorted(r[4] for r in rows);cuts=[ms[len(ms)*k//4] for k in (1,2,3)]
        p={"cuts":cuts,"row_sha":jsha(rows),"full":learn(rows,cuts,"full",0)}
        for method in ("uniform","adaptive"):p[method]={str(seed):learn(rows,cuts,method,seed) for seed in SEEDS}
        obj["fits"][m]=p
    Path(out).write_text(json.dumps(obj,separators=(",",":"),sort_keys=True)+"\n")
    print(json.dumps(times))
def route(rows,cuts,gain,budget,method,seed):
    if method=="random":key=lambda r:sha(f"x81:random:{seed}:{r[0]}".encode())
    elif method=="margin":key=lambda r:(r[4],r[0])
    elif method=="oracle":key=lambda r:(-(int(r[3]==r[1])-int(r[2]==r[1])),r[0])
    else:key=lambda r:(-gain[bisect.bisect_right(cuts,r[4])],r[4],r[0])
    ids={r[0] for r in sorted(rows,key=key)[:budget]}
    return {"rich":len(ids),"correct":sum((r[3] if r[0] in ids else r[2])==r[1] for r in rows),"selection_sha":jsha(sorted(ids))}
def eval_phase(model,out):
    x,y,d=load();assert d==model["dataset_sha"]
    rows_by={};results=[];times={}
    for m in MIX:
        rows,t=score(x,y,model["fit_ids"],model["test_ids"],m,np.array(model["centroids"]));rows_by[m]=rows;times[m]=t
        p=model["fits"][m];cuts=p["cuts"]
        for method,b in (("cheap",0),("rich",len(rows))):
            results.append(dict(mix=m,method=method,seed=0,budget=b,**route(rows,cuts,None,b,"margin",0)))
        for b in (len(rows)//4,len(rows)//2):
            for method in ("margin","oracle","full"):
                results.append(dict(mix=m,method=method,seed=0,budget=b,**route(rows,cuts,p["full"]["gains"],b,method,0)))
            for seed in SEEDS:
                for method in ("random","uniform","adaptive"):
                    gain=p[method][str(seed)]["gains"] if method!="random" else None
                    results.append(dict(mix=m,method=method,seed=seed,budget=b,**route(rows,cuts,gain,b,method,seed)))
    Path(out).write_text(json.dumps(dict(rows=rows_by,results=results),separators=(",",":"),sort_keys=True)+"\n")
    print(json.dumps(times))
if __name__=="__main__":
    if sys.argv[1]=="fit":fit_phase(sys.argv[2])
    else:eval_phase(json.loads(Path(sys.argv[2]).read_text()),sys.argv[3])
