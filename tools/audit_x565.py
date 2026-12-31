"""Independent integer oracle for fitted-head coordinate replay."""
import json,hashlib,random,sys,time
from pathlib import Path
from fractions import Fraction
import numpy as np
ROOT=Path(__file__).resolve().parents[1]

def audit(paths):
    start=time.process_time()
    runs=[json.loads(Path(p).read_text()) for p in paths]
    heads={}
    for d in (1,2):
        with np.load(ROOT/'runs/X494-replay-001'/f'depth{d}-reference.npz',allow_pickle=False) as z:
            fs=[Fraction(float(v)) for v in z['weights']]+[Fraction(float(z['bias']))]
        den=max(f.denominator for f in fs)
        assert all(den%f.denominator==0 for f in fs)
        heads[d]=(den,[int(f*den) for f in fs])
    # y is n/256; scales range 1/4 to 4; shifts multiples of 1/64.
    # Hence x has exact integer numerator on denominator1024.
    expected={}
    for r,(a,b) in enumerate(((1,0),(5,13),(7,71),(11,115))):
        rng=random.Random(56501+r)
        for j in range(256):
            expected[r,j]=[rng.randint(-16,16) for _ in range(3072)]
    stats={'normal':0,'diagnostic':0,'max_error':0.,'min_diagnostic_abs':None,'wrong_releases':0,'release_mismatch':0,'stale_mismatch':0,'releases':{'explicit':0,'fused':0}}
    aa=runs[0]['rows'];bb=runs[1]['rows']
    assert len(aa)==len(bb)==2176
    assert len({(x['depth'],x['revision'],x['index']) for x in aa})==2176
    assert aa==bb
    for row in aa:
        d,r,j=row['depth'],row['revision'],row['index']
        a,b=((1,0),(5,13),(7,71),(11,115))[r]
        n=expected[r,j] if j<256 else row['coordinates']
        assert len(n)==3072 and all(type(x)==int and -16<=x<=16 for x in n)
        import struct
        assert hashlib.sha256(struct.pack('<3072d',*(v/256 for v in n))).hexdigest()==row['vector_hash']
        den,ws=heads[d]
        z=ws[-1]*1024+sum(ws[i]*(n[(a*i+b)%3072]*(1<<((i+r)%5))+16*((i+3*r)%7-3)) for i in range(3072))
        exact=Fraction(z,den*1024)
        stats['normal' if j<256 else 'diagnostic']+=1
        if j>=256:
            cur=abs(float(exact));old=stats['min_diagnostic_abs']
            stats['min_diagnostic_abs']=cur if old is None else min(old,cur)
        for arm in ('explicit','fused'):
            v,rel=row[arm];err=abs(Fraction(v)-exact)
            assert err<=Fraction(1,10**9)*(1+abs(exact))
            stats['max_error']=max(stats['max_error'],float(err))
            assert rel==(None if abs(v)<=1e-8 else int(v>0))
            if rel is not None:
                stats['releases'][arm]+=1
                stats['wrong_releases']+=rel!=int(exact>0)
        stats['release_mismatch']+=row['explicit'][1]!=row['fused'][1]
        stats['stale_mismatch']+=row['stale']!=row['explicit'][1]
    assert all(len(x['controls'])==8 and all(c==[10,10] for c in x['controls']) for x in runs)
    stats['integrity']=not stats['wrong_releases'] and not stats['release_mismatch']
    stats['economy']=stats['integrity'] and all(x['cpu']['fused']<=.8*x['cpu']['explicit'] for x in runs)
    stats['replay_stats']=[{k:v for k,v in x.items() if k!='rows'} for x in runs]
    stats['audit_cpu']=time.process_time()-start
    return stats
if __name__=='__main__':
    print(json.dumps(audit(sys.argv[1:]),indent=2))
