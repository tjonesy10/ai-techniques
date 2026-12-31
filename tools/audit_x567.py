"""Independent reference and exact database-history expectation for X567."""
import hashlib,json,random,sys,time
from fractions import Fraction
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
HIST=['stable','same','changed','other','before','after']
PINS=['e3e4416e8080da1e0c99e0330f7797039e45725c5292443f7fd4e520263d3ea4','741d1496c4871df1088e5470e69802d1c94bd01a6b6d7b85c6513e6574e16e77']
def sha(b):return hashlib.sha256(b).hexdigest()
def identity(obj):return sha(json.dumps(obj,sort_keys=True,separators=(',',':')).encode())
def check(path):
    data=json.loads(Path(path).read_text());rows=data['rows']
    assert len(rows)==20 and len({(r['depth'],r['history'],r['fence']) for r in rows})==20
    heads=[]
    for d,pin in enumerate(PINS,1):
        p=ROOT/'runs/X494-replay-001'/f'depth{d}-reference.npz'
        assert sha(p.read_bytes())==pin
        with np.load(p,allow_pickle=False) as z:heads.append((z['weights'],float(z['bias'])))
    counters=dict(safe=0,baseline=0,stale=0,unsafe_stale=0,exits=0,mutations=0,other=0,oracle_scores=0,replays=0)
    for r in rows:
        d,h,f=r['depth'],r['history'],r['fence'];p=r['proposal']
        assert d in (1,2) and h in HIST and (f or h not in ('before','after'))
        w,b=heads[d-1]
        rng=random.Random(56700+d+100*HIST.index(h));n=[rng.randint(-16,16) for _ in range(3072)]
        x=[Fraction(n[i],256)*Fraction(2)**((i%5)-2)+Fraction(i%7-3,64) for i in range(3072)]
        score=Fraction(b)+sum(Fraction(float(wi))*xi for wi,xi in zip(w,x))
        assert abs(p['score']-float(score))<=1e-9*(1+abs(float(score)))
        verdict=None if abs(score)<=Fraction(1,10**8) else int(score>0)
        assert p['decision']==verdict
        counters['oracle_scores']+=1
        pin=PINS[d-1]
        m=dict(depth=d,epoch=0,kind='affine',a=1,b=0,scale_revision=0,shift_revision=0,head=pin)
        scale=np.asarray([2.**((i%5)-2) for i in range(3072)])
        shift=np.asarray([(i%7-3)/64 for i in range(3072)])
        # Reconstruct compiled coefficient identity, plus the independent rational
        # numerical witness above. Same NumPy dot for serialized intercept only.
        artifact=sha((w*scale).astype('<f8').tobytes()+np.asarray([b+np.dot(w,shift)],dtype='<f8').tobytes())
        binding=dict(scope='A',epoch=1,depth=d,transform=0,base=pin,map=identity(m),artifact=artifact,
                     vector=sha((np.asarray(n,dtype='<f8')/256).tobytes()))
        assert p['binding']==binding and p['request']=='request-1'
        receipt=dict(proposal=p,identity=identity(p))
        stale=h in ('same','changed')
        assert r['authority_a']==([2,d,int(h=='changed')] if stale else [1,d,0])
        assert r['authority_b']==([2,d,1] if h=='other' else [1,d,0])
        if f and stale:
            counters['stale']+=1
            assert r['code']==0 and r['result']==r['retry']==r['retry2']==['stale',None]
            assert r['count_before']==0 and r['rows']==[] and r['controls']=={}
        else:
            counters['safe' if f else 'baseline']+=1
            if not f and stale:counters['unsafe_stale']+=1
            if h=='other' and f:counters['other']+=1
            if h in ('before','after'):
                counters['exits']+=1
                assert r['code']==(71 if h=='before' else 72) and r['result'] is None
            else:
                assert r['code']==0 and r['result']==['first',receipt]
            assert r['count_before']==int(h!='before')
            assert r['retry']==['first' if h=='before' else 'replay',receipt]
            assert r['retry2']==['replay',receipt] and r['rows']==[receipt]
            counters['replays']+=1
            if f:
                assert set(r['controls'])=={'scope','epoch','depth','transform','base','map','artifact','vector','score','decision','alternate'}
                assert all(v is True for v in r['controls'].values())
                counters['mutations']+=len(r['controls'])
            else:assert not r['controls']
    assert counters==dict(safe=8,baseline=8,stale=4,unsafe_stale=4,exits=4,mutations=88,other=2,oracle_scores=20,replays=16)
    return data,counters
if __name__=='__main__':
    start=time.process_time()
    a,ca=check(sys.argv[1]);b,cb=check(sys.argv[2])
    assert a['rows']==b['rows'] and ca==cb
    print(json.dumps(dict(counters=ca,canonical_replay_sha256=identity(a['rows']),audit_cpu=time.process_time()-start,
      forward={k:v for k,v in a.items() if k!='rows'},reverse={k:v for k,v in b.items() if k!='rows'},gates=[True]*6),indent=2))
