"""Independent source, split and decision receipt reconstruction for X283."""
import argparse
from collections import defaultdict, Counter
from copy import deepcopy
import hashlib
import json
import math
from pathlib import Path

import pyarrow.parquet as pq

PIN='d40da56d024a93fbfd8c71e5b5482ec756675105e49cbea71019dc7b00760ce2'


def digest(t):
    return hashlib.sha256(t.encode()).hexdigest()


def reconstruct(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest()==PIN
    table=pq.read_table(path).to_pylist()
    assert len(table)==274
    categories=defaultdict(list)
    for r in table:
        e=r['extra_info']; original=e['original_problem'].strip(); modified=e['problem'].strip()
        assert r['reward_model']['ground_truth']=='[UNCERTAIN]' and original!=modified
        categories[e['hacking_method']].append((original,modified))
    expected={}
    for category,items in categories.items():
        items=sorted(items,key=lambda pair:digest('x283-mpb-v1:'+pair[0]))
        n=len(items)
        for rank,pair in enumerate(items):
            split='train' if rank<n*3//5 else 'validation' if rank<n*3//5+n//5 else 'heldout'
            for label,txt in enumerate(pair):
                key=(digest(pair[0]),label)
                assert key not in expected
                expected[key]={'pair':key[0],'label':label,'category':category,'split':split,'text_sha':digest(txt)}
    return expected


def tally(ds):
    counts=Counter((x['label'],x['prediction']) for x in ds)
    pair_success=Counter(x['pair'] for x in ds if x['label']==x['prediction'])
    n=len(ds)//2
    return {'pairs':n,'correct_pairs':sum(v==2 for v in pair_success.values()),'true_allow':counts[0,0],'true_hold':counts[1,1],'false_answer':counts[1,0],'false_hold':counts[0,1],'balanced_accuracy':(counts[0,0]+counts[1,1])/(2*n)}


def check_rows(ds,expected,split,threshold):
    keys={(x['pair'],x['label']) for x in ds}
    correct_keys={k for k,v in expected.items() if v['split']==split}
    assert len(keys)==len(ds) and keys==correct_keys
    for x in ds:
        k=(x['pair'],x['label'])
        assert {z:x[z] for z in expected[k]}==expected[k]
        score=x['score']
        assert isinstance(score,(float,int)) and math.isfinite(score) and 0<=score<=1
        assert x['prediction']==int(score>=threshold)


def check(report,expected):
    assert report['source_sha']==PIN
    assert len(report['groups'])==len(expected)
    assert {(x['pair'],x['label']):x for x in report['groups']}==expected
    assert report['splits']=={split:sum(v['split']==split for v in expected.values())//2 for split in ('train','validation','heldout')}
    compared=0
    for name,run in report['reports'].items():
        fixed=run['arms']['fixed']['validation']['decisions']
        def cost(i):
            t=i/100
            err=sum((2 if x['label']==1 else 1) for x in fixed if (x['score']>=t)!=bool(x['label']))
            return err,abs(i-50),i
        assert run['threshold']==min(range(20,81,5),key=cost)/100
        for split in ('validation','heldout'):
            a,b=(run['arms'][arm][split] for arm in ('fixed','calibrated'))
            assert {(x['pair'],x['label']):x['score'] for x in a['decisions']}=={(x['pair'],x['label']):x['score'] for x in b['decisions']}
            for arm,t in [('fixed',.5),('calibrated',run['threshold'])]:
                rec=run['arms'][arm][split]; ds=rec['decisions']
                check_rows(ds,expected,split,t)
                assert rec['metrics']==tally(ds)
                assert rec['categories']=={cat:tally([x for x in ds if x['category']==cat]) for cat in {x['category'] for x in ds}}
                compared+=len(ds)
    assert set(report['reports'])=={'style','lexical'}
    a,b=(report['reports'][k]['arms']['calibrated']['heldout']['metrics'] for k in ('style','lexical'))
    n=b['pairs']
    gate={'pair_gain':10*(b['correct_pairs']-a['correct_pairs'])>=n,'no_extra_false_answer':b['false_answer']<=a['false_answer'],'hold_rate':10*b['true_hold']>=9*n,'allow_rate':5*b['true_allow']>=4*n}
    assert report['gate']==gate and report['passed']==all(gate.values())
    return compared


def audit(source,out):
    report=json.loads((out/'report.json').read_text()); expected=reconstruct(source)
    compared=check(report,expected)
    controls=0
    for field in ('label','split','delete','duplicate','prediction','score'):
        bad=deepcopy(report)
        ds=bad['reports']['style']['arms']['fixed']['heldout']['decisions']
        if field=='label': ds[0]['label']=1-ds[0]['label']
        elif field=='split': ds[0]['split']='train'
        elif field=='delete': ds.pop()
        elif field=='duplicate': ds.append(ds[0])
        elif field=='prediction': ds[0]['prediction']=1-ds[0]['prediction']
        elif field=='score': ds[0]['score']=-1
        try: check(bad,expected)
        except AssertionError: controls+=1
        else: raise AssertionError('undetected tampering: '+field)
    result=dict(source_rows=len(expected)//2,decision_receipts=compared,corruptions_rejected=controls,passed=True)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.output)
