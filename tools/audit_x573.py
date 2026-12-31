"""Independent arithmetic/identity recount of X573 receipt output."""
import collections
import hashlib
import json
import math
from pathlib import Path
import re
import sys

def audit(source,report):
    raw=source.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='98b168b0a1d5677d5c9a8c7e61bc04f0fdea2f4a18733a65a3671ae993c39da7'
    selection=json.loads(Path('runs/X572-dev-001/forward.json').read_text())
    qual={v['row']:v for v in selection['qualification']}
    assert len(qual)==32 and not set(qual)&{v['row'] for v in selection['assessment']}
    rows=raw.decode().splitlines();gold={};base=collections.Counter()
    for i in qual:
        r=json.loads(rows[i]);assert r['label'] in ('True','False')
        gold[i]=r['label']=='True'
        base['always_same']+=gold[i];base['always_different']+=not gold[i]
        a,b=[set(re.findall(r'\w+',r[k].casefold()))-{r['word'].casefold()} for k in ('sentence1','sentence2')]
        base['lexical']+=(20*len(a&b)>=3*max(1,len(a|b)))==gold[i]
    assert dict(base)==report['baseline_both']
    choices={}
    for q in report['receipts']:
        i,d,v=q['row'],q['depth'],q['view'];key=(i,d,v)
        assert i in qual and d in (1,2) and v in (0,1) and key not in choices
        assert q['pair_sha256']==qual[i]['pair_sha256'] and q['group_sha256']==qual[i]['group_sha256']
        assert q['gold_same']==gold[i] and all(math.isfinite(q[k]) for k in ('a','b','log_normalizer'))
        letter='B' if q['b']>q['a'] else 'A'
        assert letter==q['choice']
        same=(letter=='A')!=bool(v)
        assert same==q['predicted_same']
        choices[key]=same
    assert len(choices)==128
    for d in (1,2):
        m=report['metrics'][str(d)]
        both=0;stable_wrong=0;unstable=0;views=[0,0]
        for i in qual:
            a,b=(choices[i,d,v] for v in (0,1))
            views[0]+=a==gold[i];views[1]+=b==gold[i]
            if a!=b:unstable+=1
            elif a==gold[i]:both+=1
            else:stable_wrong+=1
        assert (both,stable_wrong,unstable,views)==(m['both_correct'],m['stable_wrong'],m['unstable'],m['per_view_correct'])
        assert m['competent']==(both>=24 and both>=max(base.values())+4)
    return {'receipts':len(choices),'independent_counts_match':True}

if __name__=='__main__':
    import copy
    source=Path(sys.argv[1]);report=json.loads(Path(sys.argv[2]).read_text())
    result=audit(source,report);mutants=[]
    for kind in ('duplicate','missing','nonfinite','stale'):
        r=copy.deepcopy(report);rows=r['receipts']
        if kind=='duplicate':rows.append(rows[0])
        elif kind=='missing':rows.pop()
        elif kind=='nonfinite':rows[0]['a']=float('nan')
        else:rows[0]['pair_sha256']='0'*64
        try:audit(source,r)
        except (AssertionError,ValueError,KeyError):mutants.append(kind)
    assert len(mutants)==4
    result['mutants_rejected']=mutants
    Path(sys.argv[3]).write_text(json.dumps(result,indent=2)+'\n')
    print(result)
