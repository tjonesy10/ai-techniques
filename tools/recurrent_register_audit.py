"""Independent X97 final-vector verifier, reverse last-write and alternate recurrence."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

import numpy as np


def verify(r):
    assert set(r['models'])=={f'{s}/{w}' for s in (970,971,972) for w in (8,32)}
    assert [(x['seed'],x['length']) for x in r['rows']]==[(s,l) for s in (970,971,972) for l in (16,64,256)]
    checks=0
    for row in r['rows']:
        s,l=row['seed'],row['length']
        stream=np.random.default_rng(s+20000+l).integers(0,16,(l,128),dtype=np.int64)
        assert hashlib.sha256(stream.astype('<i8').tobytes()).hexdigest()==row['events_sha256']
        truth=np.zeros((128,8),dtype=int)
        window=truth.copy()
        for j,seq in enumerate(stream.T):
            for reg in range(8):
                hits=[int(x)%2 for x in seq[::-1] if x//2==reg]
                truth[j,reg]=hits[0] if hits else 0
                recent=[int(x)%2 for x in seq[-16:][::-1] if x//2==reg]
                window[j,reg]=recent[0] if recent else 0
        assert np.array_equal(truth,row['truth'])
        computed={'exact':truth,'window16':window}
        for w in (8,32):
            p={k:np.array(v) for k,v in r['models'][f'{s}/{w}'].items()}
            assert {k:v.shape for k,v in p.items()}=={'W':(16,w),'R':(w,w),'O':(w,8),'b':(w,),'c':(8,)}
            assert all(np.isfinite(v).all() for v in p.values())
            for name,sequence in ((f'rnn{w}',stream),(f'reset{w}',stream[l//2:])):
                state=np.zeros((128,w))
                for symbols in sequence:
                    onehot=np.eye(16)[symbols]
                    state=np.tanh(np.einsum('ij,jk->ik',onehot,p['W'])+np.einsum('ij,jk->ik',state,p['R'])+p['b'])
                computed[name]=(np.einsum('ij,jk->ik',state,p['O'])+p['c']>=0).astype(int)
        assert set(computed)==set(row['predictions'])==set(row['metrics'])
        for arm,p in computed.items():
            assert np.array_equal(p,row['predictions'][arm])
            matches=[sum(a==b for a,b in zip(pr,tr)) for pr,tr in zip(p.tolist(),truth.tolist())]
            assert row['metrics'][arm]=={'bits':sum(matches),'vectors':matches.count(8),'n':128}
            checks+=len(p)
    return checks


def audit(r):
    n=verify(r)
    rejected=[]
    for name in ('weight','prediction','target','event','missing'):
        k=copy.deepcopy(r)
        if name=='weight': k['models']['970/8']['c'][0]+=100
        elif name=='prediction': k['rows'][0]['predictions']['rnn8'][0][0]^=1
        elif name=='target': k['rows'][0]['truth'][0][0]^=1
        elif name=='event': k['rows'][0]['events_sha256']='0'*64
        else: k['rows'].pop()
        try: verify(k)
        except AssertionError: rejected.append(name)
        else: raise AssertionError(f'accepted {name}')
    return {'vectors_checked':n,'bits_checked':8*n,'rejected':rejected}


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);a=p.parse_args()
    print(json.dumps(audit(json.loads(a.receipt.read_text()))))
