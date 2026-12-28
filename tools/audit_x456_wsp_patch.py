"""Receipt oracle: reconstruct source-level trajectories and exact permitted edits."""
import copy
import hashlib
import json
from pathlib import Path
import random
import sys
import numpy as np


def audit(rows):
    assert len(rows)==48
    seen=set()
    rng=random.Random(4562026)
    expected=[]
    for i in range(16):
        s,a,c=2+i%7,2+i%5,16+i%5
        table=[[rng.randrange(s) for _ in range(a)] for _ in range(s)]
        initial=rng.randrange(s)
        edits=[dict(state=j//a,symbol=j%a,old=table[j//a][j%a],new=(table[j//a][j%a]+1)%s)
               for j in rng.sample(range(s*a),2)]
        seqs=[[rng.randrange(a) for _ in range(n)] for n in (0,1,2,4,8,c)]
        expected.append((table,initial,c,edits,seqs))
    n=0
    for r in rows:
        i,dtype=r['program'],r['dtype'];assert type(i)==int and 0<=i<16 and dtype in ('float64','float32','float16')
        assert (i,dtype) not in seen;seen.add((i,dtype))
        table,initial,c,edits,seqs=expected[i]
        assert (r['table'],r['initial'],r['capacity'],r['edits'])==(table,initial,c,edits)
        s,a=len(table),len(table[0]); target=copy.deepcopy(table);coords=[]
        for e in edits:
            st,sym,old,new=(e[k] for k in ('state','symbol','old','new'))
            target[st][sym]=new
            coords.extend([[st*(a+1)+sym,old],[st*(a+1)+sym,new]])
        assert r['target']==target and r['changed']==sorted(coords) and r['same_other']
        assert r['digests'][0]==r['digests'][2]!=r['digests'][1]
        assert len(set(r['identities']))==3
        for rev,tab in enumerate((table,target,table)):
            raw=json.dumps([rev,tab,initial,c,r['digests'][rev]],separators=(',',':')).encode()
            assert r['identities'][rev]==hashlib.sha256(raw).hexdigest()
        assert r['complete_match'] and r['candidate_match'] and r['immutable']
        assert len(r['controls'])==13 and all(r['controls'].values())
        want=[]
        for tag,tab in (('old',table),('new',target),('restored',table)):
            for st in range(s):
                for sym in range(a+1): want.append((tag,'finite',st,[] if sym==a else [sym],1,tab))
            for seq in seqs: want.append((tag,'seq',initial,seq,2*(len(seq)+1),tab))
        assert len(r['traces'])==len(want)
        for observed,(tag,kind,st,seq,loops,tab) in zip(r['traces'],want):
            assert observed[:5]==[tag,kind,st,seq,loops] and observed[-1] is True
            vals=[]
            for step in range(loops+1):
                pos=min(step,len(seq))
                vals.append([int(j==st) for j in range(s)]+[int(j==pos) for j in range(c+1)]+[int(step>len(seq))])
                if step<len(seq):st=tab[st][seq[step]]
            digest=hashlib.sha256(np.asarray(vals,dtype=dtype).tobytes()).hexdigest()
            assert observed[5]==digest
            n+=1
    return n


if __name__=='__main__':
    p=Path(sys.argv[1]);rows=json.loads(p.read_bytes())
    n=audit(rows); rejected=0
    for mode in ('trace','edit','duplicate'):
        bad=copy.deepcopy(rows)
        if mode=='trace':bad[0]['traces'][0][5]='0'*64
        elif mode=='edit':bad[0]['edits'][0]['new']=bad[0]['edits'][0]['old']
        else:bad[-1]=bad[0]
        try:audit(bad)
        except AssertionError:rejected+=1
    assert rejected==3
    print(json.dumps(dict(verified_traces=n,corrupt_receipts_rejected=rejected)))
