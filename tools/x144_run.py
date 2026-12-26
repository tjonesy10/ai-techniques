"""Fast QJL CPU reference; fixed vectors and shared transforms, no model inference."""
import argparse
import json
import math
import resource
import time
from pathlib import Path
import numpy as np

ARMS=("dense","rht","prototype","d-fqjl","p-fqjl")

def vectors(d):
    rng=np.random.default_rng(np.random.SeedSequence([144,d,0]))
    a,b=rng.normal(size=(2,d))
    a/=np.linalg.norm(a); b/=np.linalg.norm(b)
    eye=np.eye(d)
    q=np.stack([eye[0],eye[0],a,a])
    k=np.stack([eye[0],eye[1],b,a])
    for c in (1,2,3):
        r=np.random.default_rng(np.random.SeedSequence([144,d,c]))
        qi=r.normal(size=d); ki=r.normal(size=(32,d))
        if c==2:
            qi=math.sqrt(d)*eye[0]; ki[:]=0.
            for key in ki:
                inds=r.choice(d,4,replace=False)
                key[inds]=r.choice([-1,1],4)*math.sqrt(d/4)
            ki[0]=qi; ki[1]=.95*qi+math.sqrt(d*(1-.95**2))*eye[1]
            ki[-1]=0
        if c==3:
            ki[:4]*=4; ki[-1]=0
        q=np.vstack((q,qi));k=np.vstack((k,ki))
    return q,k

def fwht(x):
    y=np.array(x,dtype=np.float64,copy=True)
    d=y.shape[-1]; h=1
    while h<d:
        block=y.reshape(-1,d//(2*h),2,h)
        a=block[:,:,0,:].copy();b=block[:,:,1,:].copy()
        block[:,:,0,:]=a+b;block[:,:,1,:]=a-b
        h*=2
    return y/math.sqrt(d)

def random_operator(seed,d,m):
    r=np.random.default_rng(np.random.SeedSequence([seed,d,m]))
    I=np.sort(r.choice(d,m,replace=False));s=r.choice([-1,1],d).astype(np.int8);g=r.normal(size=d);p=r.permutation(d);S=r.normal(size=(m,d));noise=r.normal(size=(100,m))
    return I,s,g,p,S,noise

def evaluate(q,k,arm,I,s,g,p,S,noise):
    d=q.shape[-1];m=len(I);norm=np.linalg.norm(k,axis=1)
    x=np.vstack((q,k))
    if arm=='dense': y=x@S.T;op=S.nbytes
    elif arm=='rht': y=math.sqrt(d)*fwht(x*s)[:,I];op=I.nbytes+s.nbytes
    elif arm=='prototype': y=math.sqrt(d)*fwht(x*g)[:,I];op=I.nbytes+g.nbytes
    else:
        y=fwht(x*s)
        if arm=='p-fqjl':y=y[:,p]
        y=math.sqrt(d)*fwht(y*g)[:,I]
        op=I.nbytes+s.nbytes+g.nbytes+(p.nbytes if arm=='p-fqjl' else 0)
    tq,tk=y[:7],y[7:];correction=1.
    if arm=='d-fqjl':tk=tk+norm[:,None]*noise;correction=math.sqrt(2)
    packed=np.packbits(tk>=0,axis=1,bitorder='little')
    signs=np.unpackbits(packed,axis=1,count=m,bitorder='little').astype(np.float64)*2-1
    z=(tq@signs.T)*norm[None,:]*math.sqrt(math.pi/2)*correction/m
    dot=np.diag(z[:4,:4]);logits=np.stack([z[4+c,4+c*32:4+(c+1)*32]/math.sqrt(d) for c in range(3)])
    return dict(dot=dot.tolist(),logits=logits.tolist(),operator_bytes=int(op),packed_bytes=packed.nbytes,norm_bytes=norm.nbytes)

def main(out):
    start=time.perf_counter();out.mkdir(exist_ok=True,parents=True);times={a:0. for a in ARMS};count=0
    with (out/'receipt.jsonl').open('w') as f:
        for d in (64,128):
            q,k=vectors(d)
            for m in (d//4,d//2,d):
                for seed in range(144000,144256):
                    args=random_operator(seed,d,m)
                    for arm in ARMS:
                        t=time.perf_counter();v=evaluate(q,k,arm,*args);times[arm]+=time.perf_counter()-t
                        f.write(json.dumps(dict(d=d,m=m,seed=seed,arm=arm,**v),sort_keys=True,separators=(',',':'))+'\n');count+=1
    (out/'timing.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-start,reference_arm_s=times,rows=count,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('out',type=Path);main(a.parse_args().out)
