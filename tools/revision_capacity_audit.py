"""Independent reconstruction of X117. Never imports candidate."""
import argparse, copy, hashlib, json, time
from pathlib import Path
from collections import Counter
import numpy as np

def sha(a):
    return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def normalized(a):
    return a / np.linalg.norm(a,axis=-1,keepdims=True)
def fixtures():
    for seed in range(20261226,20261234):
        random=np.random.Generator(np.random.PCG64(seed))
        all_keys=normalized(random.normal(size=(256,64)))
        prototypes=normalized(random.normal(size=(256,64)))
        for count in (32,64,128,256):
            initial=random.choice(256,count,replace=False).astype(np.int64)
            disturbances=normalized(random.normal(size=(3,count,64)))
            keys=all_keys[:count]
            queries=np.stack([normalized(keys+s*disturbances[i]) for i,s in enumerate((0.,.25,.75))])
            modifications=[]
            for cycle in range(16):
                draws=random.integers(0,255,size=count-count//4)
                modifications.append(draws+(draws>=initial[count//4:]))
            yield seed,count,keys,prototypes,initial,queries,np.stack(modifications)

def verify(row,fixture):
    seed,n,k,v,initial,queries,mods=fixture
    assert row['seed']==seed and row['n']==n
    for field,arr in [('keys',k),('values',v),('initial',initial),('queries',queries),('changes',mods)]:
        assert row[field+'_sha']==sha(arr),field
    assert row['sizes']=={'matrix_bytes':32768,'archive_bytes':4*n,'catalog_bytes':262144}
    names=['coupled1','coupled25','difference','inferred']
    W={name:np.zeros((64,64)) for name in names}
    truth=initial.copy()
    def change(i,prev,nxt,inserting=False):
        x=k[i]; y=v[nxt]
        for name,beta in [('coupled1',1.),('coupled25',.25)]:
            w=W[name];w+=beta*((y-w@x)[:,None]*x[None,:])
        W['difference']+=(y if inserting else y-v[prev])[:,None]*x[None,:]
        inferred=W['inferred']
        old=prev if inserting else int(np.argmax(v@(inferred@x)))
        inferred+=(y if inserting else y-v[old])[:,None]*x[None,:]
        return int(not inserting and old!=prev)
    for i,y in enumerate(initial): change(i,0,y,True)
    starting={a:b.copy() for a,b in W.items()}
    snapshot=iter(row['snapshots']); writes=iter(row['wrong_old']); decisions=0
    def check(cycle,phase):
        nonlocal decisions
        r=next(snapshot)
        assert (r['cycle'],r['phase'],r['current_sha'])==(cycle,phase,sha(truth))
        closed=v[truth].T@k
        assert np.allclose(closed,W['difference'],rtol=1e-11,atol=1e-12)
        for a,w in W.items():
            assert sha(w)==r['matrix_hashes'][a],(a,cycle,phase)
            deviation=np.linalg.norm(w-starting[a])/max(np.linalg.norm(starting[a]),1e-30)
            assert abs(r['matrix_relative'][a]-deviation)<1e-12
        assert len(r['results'])==3
        for ri,noise in enumerate((0.,.25,.75)):
            result=r['results'][ri];q=queries[ri]
            assert result['noise']==noise
            scores=q@k.T; ids=np.argmax(scores,axis=1)
            top=scores[np.arange(n),ids].copy()
            scores[np.arange(n),ids]=-np.inf
            gap=top-np.max(scores,axis=1)
            assert result['alias_ids']==ids.tolist()
            assert np.allclose(result['alias_gap'],gap,rtol=1e-12,atol=1e-12)
            exact=truth.tolist();nearest=truth[ids]
            predictions={'exact-id':exact,'nearest':nearest.tolist(),'nearest-gated':np.where(gap>=.10,nearest,-1).tolist()}
            for a,w in W.items():
                # Separate row-by-row decoding, not candidate's batch matrix path.
                predictions[a]=[int(np.argmax(v@(w@x))) for x in q]
            predictions['hybrid']=[int(y) if g>=.10 and d==y else -1 for g,y,d in zip(gap,nearest,predictions['difference'])]
            assert predictions==result['pred'],(cycle,phase,noise)
            for a,p in predictions.items():
                c=Counter()
                alias_arm=a in ('nearest','nearest-gated','hybrid')
                for i,y in enumerate(p):
                    if y==-1:c['abstain']+=1
                    elif y==truth[i]:
                        c['correct']+=1;c['stable_correct' if i<n//4 else 'edited_correct']+=1
                    else:c['wrong']+=1
                    if y!=-1 and alias_arm and ids[i]!=i:c['wrong_identity_accepted']+=1
                expected={key:c[key] for key in ('correct','wrong','abstain','stable_correct','edited_correct')}
                expected['wrong_identity_accepted']=c['wrong_identity_accepted'] if alias_arm else None
                assert result['metrics'][a]==expected
                decisions+=n
    check(0,'insert')
    for cycle in range(1,17):
        for phase,new in [('changed',mods[cycle-1]),('rollback',initial[n//4:])]:
            wrong=0
            for i,y in enumerate(new,n//4):
                wrong+=change(i,truth[i],y)
                truth[i]=y
            assert next(writes)=={'cycle':cycle,'phase':phase,'wrong':wrong,'writes':len(new)}
            if cycle in (1,2,4,8,16):check(cycle,phase)
    assert next(snapshot,None) is None and next(writes,None) is None
    return decisions

def audit(path):
    started=time.perf_counter()
    rows=[json.loads(s) for s in (path/'receipt.jsonl').read_text().splitlines()]
    fs=list(fixtures());assert len(rows)==len(fs)==32
    decisions=sum(verify(r,f) for r,f in zip(rows,fs,strict=True))
    base=rows[0];fixture=fs[0]
    def forbidden(m):
        altered=copy.deepcopy(base);m(altered)
        try:verify(altered,fixture)
        except (AssertionError,KeyError,ValueError,StopIteration,IndexError):return True
        return False
    def wrong_old(r):r['wrong_old'][0]['wrong']+=1
    def stable(r):r['snapshots'][1]['current_sha']='0'*64
    def recall(r):r['snapshots'][0]['results'][0]['pred']['difference'][0]=(r['snapshots'][0]['results'][0]['pred']['difference'][0]+1)%256
    def gate(r):r['snapshots'][0]['results'][0]['pred']['hybrid'][0]=-2
    def drop(r):r['snapshots'][0]['results'].pop()
    def rollback(r):r['snapshots'][-1]['matrix_relative']['difference']=1.
    def seed(r):r['seed']+=1
    controls={m.__name__:forbidden(m) for m in (wrong_old,stable,recall,gate,drop,rollback,seed)}
    assert all(controls.values())
    receipt={'rows':len(rows),'decisions':decisions,'controls':controls,'receipt_sha':hashlib.sha256((path/'receipt.jsonl').read_bytes()).hexdigest(),'audit_s':time.perf_counter()-started}
    (path/'audit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('path',type=Path);audit(p.parse_args().path)
