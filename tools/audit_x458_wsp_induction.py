"""Independent receipt checker. No candidate induction or neural forward used."""
import hashlib
import json
from pathlib import Path
from collections import Counter
import sys
import numpy as np

POLICIES=('latest','majority','partial','passive','active','complete')
DTYPES=('float64','float32','float16')

def expected(f,r):
    truth=f['truth'];n=len(truth);a=len(truth[0]);seq=f['test'][r['case']]
    hist={(i,j):[] for i in range(n) for j in range(a)}
    for i,j,k in f['observations']:hist[i,j].append(k)
    c=r['confirmed'];p=r['policy']
    unresolved={ij for ij,v in hist.items() if len(set(v)) != 1}
    assert len(c)==(0 if p in ('latest','majority','partial') else len(unresolved) if p=='complete' else 4)
    confirmed={}
    for i,j,k in c:
        assert (i,j) in unresolved and (i,j) not in confirmed and k==truth[i][j]
        confirmed[i,j]=k
    values={}
    for (i,j),v in hist.items():
        if p=='latest': values[i,j]=v[-1] if v else i
        elif p=='majority':values[i,j]=min(set(v),key=lambda k:(-v.count(k),k)) if v else i
        elif (i,j) in confirmed:values[i,j]=confirmed[i,j]
        elif len(set(v))==1:values[i,j]=v[0]
        else:values[i,j]=n
    ref=[0];gold=[0]
    for symbol in seq:
        gold.append(truth[gold[-1]][symbol])
        ref.append(n if ref[-1]==n else values[ref[-1],symbol])
    status='hold' if n in ref else 'correct' if ref==gold else 'wrong'
    count=0
    for x,y in zip(ref[1:],gold[1:]):
        if x!=y:break
        count+=1
    assert ref==r['pred'] and status==r['status'] and count==r['prefix']
    if p in ('latest','majority'):
        assert r['hashes']=={} and 'readouts' not in r
        return status,count,0
    assert set(r['hashes'])==set(DTYPES)==set(r['readouts'])
    l=len(seq);positions=33
    readouts=[[ref[min(t,l)],min(t,l),int(t>l)] for t in range(2*(l+1)+1)]
    for d in DTYPES:
        assert readouts==r['readouts'][d]
        truth_tensor=np.zeros((len(readouts),n+1+positions+1),dtype=d)
        for t,(state,pos,halt) in enumerate(readouts):
            truth_tensor[t,state]=1
            truth_tensor[t,n+1+pos]=1
            truth_tensor[t,-1]=halt
        assert hashlib.sha256(truth_tensor.tobytes()).hexdigest()==r['hashes'][d]
    return status,count,len(DTYPES)


def audit(path):
    fixtures=json.loads((path/'fixtures.json').read_text())
    receipts=[json.loads(l) for l in (path/'receipts.jsonl').read_text().splitlines()]
    data={f['index']:f for f in fixtures}
    assert len(data)==24 and len(receipts)==24*12*6
    counts={p:Counter() for p in POLICIES}
    used=set();traces=0
    for r in receipts:
        key=r['index'],r['case'],r['policy']
        assert key not in used;used.add(key)
        status,prefix,k=expected(data[r['index']],r)
        counts[r['policy']][status]+=1
        counts[r['policy']]['prefix']+=prefix
        traces+=k
    assert used=={(i,j,p) for i in range(24) for j in range(12) for p in POLICIES}
    # Detect a changed receipt even if final answer unchanged.
    sample=next(r for r in receipts if r.get('readouts'))
    sample=json.loads(json.dumps(sample))
    sample['hashes']['float32']='0'*64
    try:expected(data[sample['index']],sample)
    except AssertionError:mutant=True
    else:mutant=False
    return dict(counts=counts,trace_hashes=traces,mutant_rejected=mutant)


if __name__=='__main__':
    path=Path(sys.argv[1]);print(json.dumps(audit(path),indent=2))
