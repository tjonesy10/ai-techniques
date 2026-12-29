import copy,gzip,hashlib,json,random,sys,time
from pathlib import Path
import numpy as np
from tools.audit_x460_wsp_conformance import WORDS,labeled_bank,small_bank,sig,counter
MODES=('guess','passive','active','full')
def audit_case(r,pred):
    i=r['index'];teach=r['teacher'];truth=np.array(sig(teach));rng=random.Random(4629000+i)
    ambiguous=[rng.random()<.15 for _ in WORDS];guess=[int(y)^(rng.random()<.2) for y in truth];order=list(range(127));rng.shuffle(order)
    panel=[[rng.randrange(2) for _ in range(n)] for n in (8,12,16,24) for _ in range(2)]
    assert (r['guesses'],r['order'],r['panel'])==(guess,order,panel)
    for q,y in enumerate(truth):
        label='unresolved' if ambiguous[q] else ['zero','one'][y]
        expected=f'Observation {q} revision 2: {label}.'
        assert r['sources'][q]==expected and r['manifest'][str(q)]==hashlib.sha256(expected.encode()).hexdigest()
    totals={}
    for mode in MODES:
        ids=np.arange(len(pred));trail=[]
        if mode=='guess':
            errors=np.sum(pred[:,order[:32]]!=np.array(guess)[order[:32]],axis=1)
            ids=np.flatnonzero(errors==errors.min())[:1];trail=[[q,guess[q],None] for q in order[:32]]
        else:
            visited=set()
            for j in range(127 if mode=='full' else 32):
                if mode=='active':
                    if len(ids)<=1:break
                    counts=np.count_nonzero(pred[ids],axis=0)
                    q=max((x for x in range(127) if x not in visited),key=lambda v:(min(counts[v],len(ids)-counts[v]),-v))
                    if min(counts[q],len(ids)-counts[q])==0:break
                else:q=order[j]
                visited.add(q)
                if ambiguous[q]:mask=3
                else:mask=int(2**truth[q]);ids=ids[pred[ids,q]==truth[q]]
                trail.append([q,mask,len(ids)])
        a=r['arms'][mode];assert a['trail']==trail and a['left']==len(ids)
        answers=([int(z) if all(pred[ids,q]==z) else None for q,z in enumerate(pred[ids[0]])] if len(ids) else [None]*127)
        assert answers==a['answers']
        candidate=a['candidate']
        if len(ids)==1:
            assert candidate and sig(candidate)==tuple(pred[ids[0]]) and counter(candidate,teach)==a['witness']
        else:assert candidate is None and a['witness'] is None
        if mode=='active' and candidate:
            expected=[list(sig(candidate,[tuple(w[:j]) for j in range(len(w)+1)])) for w in panel]
            assert a['neural']==expected
        else:assert a['neural']==[]
        totals[mode]=dict(correct=int(candidate is not None and a['witness'] is None),false=int(a['witness'] is not None),hold=int(candidate is None),queries=len(trail),symbols=sum(len(WORDS[q]) for q,_,_ in trail),ambiguous=sum(mask==3 for _,mask,_ in trail) if mode!='guess' else 0,covered=sum(x is not None for x in answers),wrong=sum(int(x is not None and x!=y) for x,y in zip(answers,truth)))
    return totals
def main(path):
    start=time.process_time();raw=gzip.decompress((path/'receipts.json.gz').read_bytes());rows=json.loads(raw);score=json.loads((path/'score.json').read_text())
    bank=labeled_bank();pred=np.unpackbits(bank,axis=1)[:,:127];bh=hashlib.sha256(bank.tobytes()).hexdigest();assert bh==score['bank_sha256']=='c30d54c953ee537b80b5df80787a0a6162254ef55cfe3c8ee3121a23f0c49bb5'
    _,small=small_bank();low={sig(m) for m in small};banned=set()
    for old in (json.loads(Path('runs/X459-dev-001/fixtures.json').read_text())['fixtures'],*[json.loads(gzip.decompress(Path(f'runs/X{k}-dev-001/receipts.json.gz').read_bytes())) for k in (460,461)]):
        banned.update(sig(x['teacher']) for x in old)
    rng=random.Random(4622026);expected=[(g,idx) for g,n in [('three',24),('four',40)] for idx in rng.sample([i for i,row in enumerate(pred) if (tuple(row) in low)==(g=='three') and tuple(row) not in banned],n)]
    assert len(rows)==68;groups={};compiled=0
    for i,r in enumerate(rows):
        assert r['index']==i
        if i<64:
            g,idx=expected[i];assert r['group']==g and sig(r['teacher'])==tuple(pred[idx])
        else:
            pat=('0110','1001','00101','11010')[i-64];assert r['group']=='outside'
            for w in WORDS:assert sig(r['teacher'],[w])[0]==int(pat in ''.join(map(str,w)))
        result=audit_case(r,pred)
        for mode,metrics in result.items():
            s=groups.setdefault(r['group'],{}).setdefault(mode,{k:0 for k in metrics})
            for k,v in metrics.items():s[k]+=v
        if i<64 and r['arms']['active']['candidate']:
            for w,bits in zip(r['panel'],r['arms']['active']['neural']):
                assert bits==list(sig(r['teacher'],[tuple(w[:j]) for j in range(len(w)+1)]));compiled+=1
    assert groups=={g:{m:{k:v for k,v in a.items() if k!='cpu_s'} for m,a in modes.items()} for g,modes in score['groups'].items()}
    rejects=0
    for mode in ('source','query','answer'):
        r=copy.deepcopy(rows[0])
        if mode=='source':r['sources'][0]+=' '
        if mode=='query':r['arms']['active']['trail'][0][0]^=1
        if mode=='answer':r['arms']['guess']['answers'][0]^=1
        try:audit_case(r,pred)
        except AssertionError:rejects+=1
        else:raise AssertionError('accepted corruption')
    assert rejects==3 and hashlib.sha256(raw).hexdigest()==score['receipt_sha256']
    (path/'audit.json').write_text(json.dumps(dict(groups=groups,compiled_exact=compiled,histories=272,corruptions_rejected=rejects,cpu_s=time.process_time()-start,receipt_sha256=score['receipt_sha256']),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
