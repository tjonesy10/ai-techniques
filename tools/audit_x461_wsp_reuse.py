"""Independently reconstruct query decisions, source labels and cohort."""
import copy,gzip,hashlib,json,random,sys,time
from pathlib import Path
import numpy as np
from tools.audit_x460_wsp_conformance import WORDS,labeled_bank,small_bank,sig,counter
MODES=('cold','cost','retained','reset')
def expected_cohort(pred,low):
    banned=set()
    for rows in (json.loads(Path('runs/X459-dev-001/fixtures.json').read_text())['fixtures'],json.loads(gzip.decompress(Path('runs/X460-dev-001/receipts.json.gz').read_bytes()))):
        banned.update(sig(x['teacher']) for x in rows)
    rng=random.Random(4612026)
    low=set(low.tolist())
    return [(g,idx) for g,n in [('three',32),('four',48)] for idx in rng.sample([i for i,row in enumerate(pred) if (i in low)==(g=='three') and tuple(row) not in banned],n)]
def out(m,w):
    st=0
    for x in w:st=m['table'][st][x]
    return m['outputs'][st]
def replay(r,mode,pred,low):
    truth=sig(r['teacher'])
    vis=np.arange(len(pred)); small=low.copy()
    phase='small' if mode in ('retained','reset') else 'full'
    trail=[]
    while len(vis)>1:
        if phase=='small' and len(small)<=1:
            phase='full' if len(small)==0 else 'challenge';continue
        if phase=='challenge':
            score=np.count_nonzero(pred[vis]!=pred[small[0]],axis=0)
            q=int(score.argmax());assert score[q]>0
        else:
            pool=small if phase=='small' else vis
            ones=np.count_nonzero(pred[pool],axis=0)
            score=np.minimum(ones,len(pool)-ones)
            # rational key ordering using exact fractions only in cost arm
            if mode=='cost':
                from fractions import Fraction
                q=max(range(len(WORDS)),key=lambda j:Fraction(int(score[j]),1+len(WORDS[j])))
            else:q=int(score.argmax())
            assert score[q]>0
        y=truth[q];vis=vis[pred[vis,q]==y];small=small[pred[small,q]==y]
        trail.append([phase,q,y,len(vis),len(small)])
        if phase=='challenge' and not len(small):
            phase='full'
            if mode=='reset':vis=np.arange(len(pred));small=low.copy()
    got=r['arms'][mode];assert trail==got['trail'] and len(vis)==got['left']
    if len(vis)==1:
        m=got['candidate'];assert sig(m)==tuple(pred[vis[0]])
        assert counter(m,r['teacher'])==got['witness']
        assert [[out(r['teacher'],w),out(m,w)] for w in r['panel']]==got['panel_checks']
    else:assert got['candidate'] is None and got['witness'] is None and got['panel_checks']==[]
def main(path):
    cpu=time.process_time();raw=gzip.decompress((path/'receipts.json.gz').read_bytes());records=json.loads(raw);score=json.loads((path/'score.json').read_text())
    bank=labeled_bank();pred=np.unpackbits(bank,axis=1)[:,:127]
    assert hashlib.sha256(bank.tobytes()).hexdigest()==score['bank_sha256']=='c30d54c953ee537b80b5df80787a0a6162254ef55cfe3c8ee3121a23f0c49bb5'
    _,m=small_bank();s={sig(x) for x in m};low=np.array([i for i,row in enumerate(pred) if tuple(row) in s]);assert len(low)==1054
    expected=expected_cohort(pred,low);patterns=('0011','0101','1100','1010','00110','01010','11001','10101')
    assert len(records)==88
    totals={}
    for i,r in enumerate(records):
        assert r['index']==i
        if i<80:
            group,idx=expected[i];assert r['group']==group and sig(r['teacher'])==tuple(pred[idx])
        else:
            assert r['group']=='outside'
            pat=patterns[i-80]
            for n in range(10):
              for x in range(2**n):
                w=format(x,f'0{n}b') if n else ''
                assert out(r['teacher'],list(map(int,w)))==int(pat in w)
        rng=random.Random(4619000+i);assert r['panel']==[[rng.randrange(2) for _ in range(n)] for n in (8,12,16,24) for _ in range(4)]
        for mode in MODES:
            replay(r,mode,pred,low)
            arm=r['arms'][mode];tr=arm['trail'];mr=any(a!=b for a,b in arm['panel_checks'])
            t=totals.setdefault(r['group'],{}).setdefault(mode,dict(correct=0,false=0,hold=0,panel_reject=0,false_after_panel=0,calls=0,symbols=0,repeat=0))
            t['correct']+=arm['candidate'] is not None and arm['witness'] is None;t['false']+=arm['witness'] is not None;t['hold']+=arm['candidate'] is None;t['panel_reject']+=mr;t['false_after_panel']+=arm['witness'] is not None and not mr;t['calls']+=len(tr);t['symbols']+=sum(len(WORDS[x[1]]) for x in tr);t['repeat']+=len(tr)-len({x[1] for x in tr})
    assert totals=={g:{m:{k:v for k,v in a.items() if k!='cpu_s'} for m,a in modes.items()} for g,modes in score['groups'].items()}
    rejects=0
    for field in ('query','response'):
        r=copy.deepcopy(records[0]);r['arms']['cold']['trail'][0][1 if field=='query' else 2]^=1
        try:replay(r,'cold',pred,low)
        except AssertionError:rejects+=1
        else:raise AssertionError('accepted corrupted receipt')
    assert rejects==2 and hashlib.sha256(raw).hexdigest()==score['receipt_sha256']
    (path/'audit.json').write_text(json.dumps(dict(cases=88,histories=352,corruptions_rejected=rejects,bank_sha256=score['bank_sha256'],receipt_sha256=score['receipt_sha256'],totals=totals,cpu_s=time.process_time()-cpu),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
