"""Independent dense-matrix implementation, source cohorts and metrics for X144."""
import argparse
import json
import math
import hashlib
from pathlib import Path
import numpy as np

ARMS=("dense","rht","prototype","d-fqjl","p-fqjl")

def exact_inputs(d):
    r=np.random.Generator(np.random.PCG64(np.random.SeedSequence([144,d,0])))
    a,b=r.standard_normal((2,d));a=a/(a@a)**.5;b=b/(b@b)**.5
    u=np.zeros(d);u[0]=1;v=np.roll(u,1)
    queries=[u,u,a,a];keys=[u,v,b,a];values=[]
    for c in [1,2,3]:
        r=np.random.Generator(np.random.PCG64(np.random.SeedSequence([144,d,c])))
        x=r.standard_normal(d);K=r.standard_normal((32,d))
        if c==2:
            x=u*np.sqrt(d);K=np.zeros_like(K)
            for i in range(32):
                ix=r.choice(d,size=4,replace=False);K[i,ix]=r.choice([-1,1],size=4)*np.sqrt(d/4)
            K[0]=x;K[1]=.95*x+v*np.sqrt(d*(1-.95**2));K[31]=0
        if c==3:
            K[:4]=4*K[:4];K[31]=0
        queries.append(x);keys.extend(K);values.append(r.standard_normal((32,8)))
    return np.stack(queries),np.stack(keys),np.stack(values)

def hadamard(d):
    # explicit Sylvester entries, independent of butterfly
    return np.array([[(-1)**((i&j).bit_count()%2) for j in range(d)] for i in range(d)])/np.sqrt(d)

def operators(seed,d,m,H):
    rng=np.random.Generator(np.random.PCG64(np.random.SeedSequence([seed,d,m])))
    I=sorted(rng.choice(d,size=m,replace=False));s=rng.choice([-1,1],size=d);g=rng.standard_normal(d);p=rng.permutation(d)
    dense=rng.standard_normal((m,d));noise=rng.standard_normal((100,m))
    last=np.sqrt(d)*H[I,:];first=H*s
    # T is (m,d): P acts on first's rows
    return {'dense':dense,'rht':last*s,'prototype':last*g,'d-fqjl':(last*g)@first,'p-fqjl':(last*g)@first[p]},noise

def expect(q,k,T,noise,d,m,arm):
    norm=np.sqrt(np.sum(k*k,axis=1))
    Q=T@q.T; K=T@k.T
    if arm=="rht":
        # Exact cancellation of equal signed coordinate magnitudes is a tie,
        # not an arbitrary BLAS rounding sign. The RHT entries are ±1.
        for i,j in np.argwhere(abs(K)<1e-12):
            K[i,j]=math.fsum(float(a)*float(b) for a,b in zip(T[i],k[j]))
    if arm=='d-fqjl': K+=noise.T*norm
    # independent sign-linear estimator; no packing in audit
    E=math.sqrt(math.pi/2)*(Q.T@np.where(K>=0,1.,-1.))*norm/m
    if arm=='d-fqjl':E*=np.sqrt(2)
    dots=np.array([E[i,i] for i in range(4)])
    logits=np.stack([E[4+i,4+32*i:36+32*i]/np.sqrt(d) for i in range(3)])
    op={'dense':m*d*8,'rht':8*m+d,'prototype':8*m+8*d,'d-fqjl':8*m+9*d,'p-fqjl':8*m+17*d}[arm]
    return dots,logits,op

def check(r,key,D,L,op):
    d,m,seed,arm=key
    assert (r['d'],r['m'],r['seed'],r['arm'])==key
    assert np.asarray(r['dot']).shape==(4,) and np.asarray(r['logits']).shape==(3,32)
    assert np.allclose(r['dot'],D,rtol=0,atol=1e-10) and np.allclose(r['logits'],L,rtol=0,atol=1e-10)
    assert r['operator_bytes']==op and r['packed_bytes']==100*((m+7)//8) and r['norm_bytes']==800
    assert abs(r['logits'][1][-1])<1e-10 and abs(r['logits'][2][-1])<1e-10

def softmax(x):
    z=np.exp(x-np.max(x,axis=-1,keepdims=True));return z/np.sum(z,axis=-1,keepdims=True)

def main(path):
    lines=iter(path.open());summary={};count=0;controls=0
    for d in (64,128):
        q,k,values=exact_inputs(d);H=hadamard(d)
        D=np.einsum('ij,ij->i',q[:4],k[:4]);L=np.stack([k[4+32*i:36+32*i]@q[4+i]/math.sqrt(d) for i in range(3)])
        P=softmax(L);O=np.einsum('ij,ijk->ik',P,values)
        for m in (d//4,d//2,d):
            rows={a:[] for a in ARMS}
            for seed in range(144000,144256):
                Ts,noise=operators(seed,d,m,H)
                for arm in ARMS:
                    r=json.loads(next(lines));key=d,m,seed,arm;dot,logits,op=expect(q,k,Ts[arm],noise,d,m,arm)
                    check(r,key,dot,logits,op);count+=1
                    if controls==0:
                        for field,value in [('d',d+1),('seed',seed+1),('dot',[999.]*4),('logits',[[999.]*32]*3),('packed_bytes',-1),('operator_bytes',op+1)]:
                            bad={**r,field:value}
                            try:check(bad,key,dot,logits,op)
                            except AssertionError:controls+=1
                            else:raise AssertionError('corruption accepted '+field)
                    rows[arm].append(r)
            metrics={}
            for arm,rr in rows.items():
                derror=np.array([r['dot'] for r in rr])-D
                est=np.array([r['logits'] for r in rr]);le=est-L
                probs=softmax(est);tv=np.sum(abs(probs-P),axis=-1)/2
                outputs=np.einsum('sij,ijk->sik',probs,values)
                rel=np.linalg.norm(outputs-O,axis=-1)/np.maximum(np.linalg.norm(O,axis=-1),1e-12)
                metrics[arm]=dict(dot_bias=derror.mean(0).tolist(),dot_se=(derror.std(0,ddof=1)/16).tolist(),dot_rmse=float(np.sqrt(np.mean(derror**2))),dot_p95=float(np.quantile(abs(derror),.95)),logit_rmse=float(np.sqrt(np.mean(le**2))),mean_tv=float(tv.mean()),tv_by_cohort=tv.mean(0).tolist(),top_key=float(np.mean(np.argmax(est,axis=-1)==np.argmax(L,axis=-1))),output_rel_l2=float(rel.mean()),operator_bytes=rr[0]['operator_bytes'],packed_bytes=rr[0]['packed_bytes'],norm_bytes=rr[0]['norm_bytes'])
            base=metrics['dense']
            for arm in ['d-fqjl','p-fqjl']:
                o=metrics[arm];o['gates']={'bias':bool(np.all(np.abs(o['dot_bias'])<=np.maximum(.025,3*np.array(o['dot_se'])))),'rmse':o['dot_rmse']<=1.15*base['dot_rmse'],'tv':o['mean_tv']<=1.1*base['mean_tv'],'top_key':o['top_key']>=base['top_key']-.05,'operator':o['operator_bytes']<=.25*base['operator_bytes']}
            summary[f'{d}-{m}']=metrics
    assert next(lines,None) is None and controls==6
    print(json.dumps(dict(rows=count,corruptions_rejected=controls,receipt_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),metrics=summary),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);main(p.parse_args().receipt)
