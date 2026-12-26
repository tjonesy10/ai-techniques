"""X98 scratch-built update-gated recurrent memory on benign register tasks."""
import argparse
import hashlib
import json
import time
from pathlib import Path

import numpy as np
from recurrent_register import exact, targets

SEEDS=(980,981,982)
LENGTHS=(16,64,256)


def events(rng,batch,length):
    order=np.stack([rng.permutation(8) for _ in range(batch)],axis=1)
    initial=2*order+rng.integers(0,2,(8,batch))
    indices=rng.integers(0,4,(length-8,batch))
    later=2*np.take_along_axis(order[:4],indices,axis=0)+rng.integers(0,2,(length-8,batch))
    dormant=np.zeros((batch,8),dtype=bool)
    dormant[np.arange(batch)[None,:],order[4:]]=True
    return np.concatenate([initial,later]),dormant


def init(seed,width,gated):
    rng=np.random.default_rng(seed+10000)
    p=dict(W=rng.normal(0,1/np.sqrt(16),(16,width)),
           R=rng.normal(0,1/np.sqrt(width),(width,width)),
           O=rng.normal(0,1/np.sqrt(width),(width,8)),
           b=np.zeros(width),c=np.zeros(8))
    if gated:
        p.update(Wg=rng.normal(0,1/np.sqrt(16),(16,width)),
                 Rg=rng.normal(0,1/np.sqrt(width),(width,width)),bg=np.zeros(width))
    return p


def sig(x):
    return 1/(1+np.exp(-x))


def forward(p,e):
    h=[np.zeros((e.shape[1],len(p['b'])))]
    u=[];g=[]
    for row in e:
        old=h[-1]
        cand=np.tanh(p['W'][row]+old@p['R']+p['b'])
        u.append(cand)
        if 'Wg' in p:
            gate=sig(p['Wg'][row]+old@p['Rg']+p['bg'])
            g.append(gate)
            h.append((1-gate)*old+gate*cand)
        else:
            h.append(cand)
    return h,u,g


def loss_gradient(p,e,y,grad=True):
    h,u,g=forward(p,e)
    hh=np.stack(h[1:])
    z=hh@p['O']+p['c']
    loss=float(np.mean(np.logaddexp(0,z)-y*z))
    if not grad:
        return loss
    dz=(sig(z)-y)/y.size
    width=len(p['b'])
    out={k:np.zeros_like(v) for k,v in p.items()}
    out['O']=hh.reshape(-1,width).T@dz.reshape(-1,8)
    out['c']=dz.sum(axis=(0,1))
    carry=np.zeros_like(h[0])
    for t in reversed(range(len(e))):
        dh=dz[t]@p['O'].T+carry
        if g:
            da=dh*g[t]*(1-u[t]**2)
            dg=dh*(u[t]-h[t])*g[t]*(1-g[t])
            np.add.at(out['Wg'],e[t],dg)
            out['Rg']+=h[t].T@dg
            out['bg']+=dg.sum(axis=0)
            carry=dh*(1-g[t])+dg@p['Rg'].T+da@p['R'].T
        else:
            da=dh*(1-u[t]**2)
            carry=da@p['R'].T
        np.add.at(out['W'],e[t],da)
        out['R']+=h[t].T@da
        out['b']+=da.sum(axis=0)
    return loss,out


def gradient_audit():
    e,_=events(np.random.default_rng(1980),3,16)
    y=targets(e)
    result={}
    for gated in (False,True):
        p=init(1980,4,gated)
        _,g=loss_gradient(p,e,y)
        rng=np.random.default_rng(1981)
        errors=[]
        for _ in range(3):
            direction={k:rng.normal(size=v.shape) for k,v in p.items()}
            norm=np.sqrt(sum(np.sum(v*v) for v in direction.values()))
            direction={k:v/norm for k,v in direction.items()}
            plus={k:v+1e-5*direction[k] for k,v in p.items()}
            minus={k:v-1e-5*direction[k] for k,v in p.items()}
            fd=(loss_gradient(plus,e,y,False)-loss_gradient(minus,e,y,False))/(2e-5)
            actual=sum(np.sum(g[k]*direction[k]) for k in p)
            error=abs(fd-actual)
            assert error<1e-6
            errors.append(float(error))
        result['gated' if gated else 'vanilla']=errors
    return result


def train(seed,gated):
    p=init(seed,32,gated)
    m={k:np.zeros_like(v) for k,v in p.items()}
    v={k:np.zeros_like(x) for k,x in p.items()}
    stream=np.random.default_rng(seed)
    for step in range(1,601):
        e,_=events(stream,64,16)
        _,g=loss_gradient(p,e,targets(e))
        for k in p:
            m[k]=.9*m[k]+.1*g[k]
            v[k]=.999*v[k]+.001*g[k]**2
            p[k]-=.003*(m[k]/(1-.9**step))/(np.sqrt(v[k]/(1-.999**step))+1e-8)
    assert all(np.isfinite(v).all() for v in p.values())
    return p


def recurrent(p,e):
    h=np.zeros((e.shape[1],len(p['b'])))
    for row in e:
        u=np.tanh(p['W'][row]+h@p['R']+p['b'])
        if 'Wg' in p:
            g=sig(p['Wg'][row]+h@p['Rg']+p['bg'])
            h=(1-g)*h+g*u
        else:
            h=u
    return (h@p['O']+p['c']>=0).astype(np.uint8)


def score(pred,truth,dormant):
    m=pred==truth
    return dict(n=len(truth),vectors=int(m.all(axis=1).sum()),bits=int(m.sum()),
                dormant_vectors=int((m|~dormant).all(axis=1).sum()),
                dormant_bits=int(m[dormant].sum()),
                volatile_vectors=int((m|dormant).all(axis=1).sum()),
                volatile_bits=int(m[~dormant].sum()))


def run():
    receipt={'gradient_errors':gradient_audit(),'models':{},'rows':[]}
    times={'train':{},'inference':{}}
    for seed in SEEDS:
        models={}
        for gated in (False,True):
            name='gated' if gated else 'vanilla'
            t=time.perf_counter();p=train(seed,gated)
            times['train'][f'{seed}/{name}']=time.perf_counter()-t
            models[name]=p
            receipt['models'][f'{seed}/{name}']={k:v.tolist() for k,v in p.items()}
        for length in LENGTHS:
            e,dormant=events(np.random.default_rng(seed+30000+length),128,length)
            truth=exact(e)
            row={'seed':seed,'length':length,'digest':hashlib.sha256(e.astype('<i8').tobytes()).hexdigest(),
                 'truth':truth.tolist(),'dormant':dormant.tolist(),'predictions':{},'metrics':{}}
            arms={'exact':lambda:exact(e),'window16':lambda:exact(e,16)}
            for name,p in models.items():
                arms[name]=lambda p=p:recurrent(p,e)
            for name,f in arms.items():
                pred=f()
                row['predictions'][name]=pred.tolist()
                row['metrics'][name]=score(pred,truth,dormant)
                timing=[]
                for _ in range(5):
                    t=time.perf_counter();f();timing.append(time.perf_counter()-t)
                times['inference'][f'{seed}/{length}/{name}']=float(np.median(timing))
            receipt['rows'].append(row)
    return receipt,times


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('receipt',type=Path);parser.add_argument('timing',type=Path)
    a=parser.parse_args();r,t=run()
    a.receipt.write_text(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n')
    a.timing.write_text(json.dumps(t,indent=2)+'\n')
