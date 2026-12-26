"""Alternate scalar last-write and vectorized independent neural forward audit."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np


def verify(r):
    assert [(r['seed'],r['length']) for r in r['rows']]==[(s,l) for s in (980,981,982) for l in (16,64,256)]
    assert set(r['models'])=={f'{s}/{a}' for s in (980,981,982) for a in ('vanilla','gated')}
    assert set(r['gradient_errors'])=={'vanilla','gated'}
    assert all(len(v)==3 and all(0<=e<1e-6 for e in v) for v in r['gradient_errors'].values())
    checked=0
    for row in r['rows']:
        s,l=row['seed'],row['length']
        rng=np.random.default_rng(s+30000+l)
        orders=[rng.permutation(8).tolist() for _ in range(128)]
        initial=rng.integers(0,2,(8,128))
        index=rng.integers(0,4,(l-8,128));bits=rng.integers(0,2,(l-8,128))
        seqs=[[2*order[t]+int(initial[t,j]) for t in range(8)]+[2*order[index[t,j]]+int(bits[t,j]) for t in range(l-8)] for j,order in enumerate(orders)]
        e=np.array(seqs,dtype='<i8').T
        assert hashlib.sha256(e.tobytes()).hexdigest()==row['digest']
        truth=np.empty((128,8),dtype=int);window=truth.copy();mask=np.empty((128,8),dtype=bool)
        for j,seq in enumerate(seqs):
            volatile={x//2 for x in seq[:4]}
            assert set(x//2 for x in seq[8:])<=volatile
            for reg in range(8):
                mask[j,reg]=reg not in volatile
                writes=[x%2 for x in reversed(seq) if x//2==reg]
                assert writes
                truth[j,reg]=writes[0]
                if mask[j,reg]: assert len(writes)==1
                recent=[x%2 for x in reversed(seq[-16:]) if x//2==reg]
                window[j,reg]=recent[0] if recent else 0
        assert np.array_equal(truth,row['truth'])
        assert np.array_equal(mask,row['dormant'])
        predicted={'exact':truth,'window16':window}
        for name in ('vanilla','gated'):
            p={k:np.asarray(v) for k,v in r['models'][f'{s}/{name}'].items()}
            expected={'W':(16,32),'R':(32,32),'O':(32,8),'b':(32,),'c':(8,)}
            if name=='gated':expected.update(Wg=(16,32),Rg=(32,32),bg=(32,))
            assert {k:v.shape for k,v in p.items()}==expected
            assert all(np.isfinite(v).all() for v in p.values())
            h=np.zeros((128,32))
            for symbols in e:
                x=np.eye(16)[symbols]
                u=np.tanh(np.einsum('ij,jk->ik',x,p['W'])+np.einsum('ij,jk->ik',h,p['R'])+p['b'])
                if name=='gated':
                    z=np.einsum('ij,jk->ik',x,p['Wg'])+np.einsum('ij,jk->ik',h,p['Rg'])+p['bg']
                    g=1/(1+np.exp(-z))
                    h=h+g*(u-h)
                else:h=u
            predicted[name]=(np.einsum('ij,jk->ik',h,p['O'])+p['c']>=0).astype(int)
        assert set(predicted)==set(row['predictions'])==set(row['metrics'])
        for name,p in predicted.items():
            assert np.array_equal(p,row['predictions'][name])
            correct=0;dorm=0;vol=0;nb=0;db=0;vb=0
            for j in range(128):
                d=sum(int(p[j,i]==truth[j,i]) for i in range(8) if mask[j,i])
                v=sum(int(p[j,i]==truth[j,i]) for i in range(8) if not mask[j,i])
                correct+=d+v==8;dorm+=d==4;vol+=v==4;nb+=d+v;db+=d;vb+=v
            assert row['metrics'][name]==dict(n=128,vectors=correct,bits=nb,dormant_vectors=dorm,dormant_bits=db,volatile_vectors=vol,volatile_bits=vb)
            checked+=len(p)
    return checked


def audit(r):
    n=verify(r)
    rejected=[]
    for name in ('weight','prediction','mask','target','digest','missing'):
        k=copy.deepcopy(r)
        if name=='weight':k['models']['980/gated']['c'][0]+=100
        elif name=='prediction':k['rows'][0]['predictions']['gated'][0][0]^=1
        elif name=='mask':k['rows'][0]['dormant'][0][0]=not k['rows'][0]['dormant'][0][0]
        elif name=='target':k['rows'][0]['truth'][0][0]^=1
        elif name=='digest':k['rows'][0]['digest']='0'*64
        else:k['rows'].pop()
        try:verify(k)
        except AssertionError:rejected.append(name)
        else:raise AssertionError(name)
    return {'vectors_checked':n,'bits_checked':n*8,'rejected':rejected}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);a=p.parse_args()
    print(json.dumps(audit(json.loads(a.receipt.read_text()))))
