"""Independent scoring check using regex token boundaries, typed equality and donor receipts."""
import argparse, collections, hashlib,json,re,unicodedata
from pathlib import Path
from tools.x305_api_argument_support import parse,variants,POLICIES
def norm(v):
    return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKC',str(v)).casefold()))
def sha(v):return hashlib.sha256(json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
def check(s,val,key=None):
    v=norm(val)
    if not v:return False
    pattern=r'(?<!\S)'+re.escape(v)+r'(?!\S)'
    if key is None:return bool(re.search(pattern,norm(s)))
    cues={x for x in norm(key.replace('_',' ')).split() if len(x)>1}
    st=norm(s)
    for m in re.finditer('(?='+pattern+')',st):
        i=m.start();j=i+len(v)
        if cues & set(st[:i].split()[-4:]+st[j:].split()[:4]):return True
    return False
def audit(source,out):
    dev,test,counts=parse(source)
    donors={r['key']:r for r in dev}
    rows=[json.loads(l) for l in (out/'rows.jsonl').read_text().splitlines()]
    receipts={(r['key'],r['mutation']):r for r in rows}
    assert len(receipts)==len(rows)
    expected_total=0;totals=collections.Counter()
    for case in test:
        for mu,args,detail in variants(case,dev):
            expected_total+=1;r=receipts[(case['key'],mu)]
            assert r['group']==case['group'] and r['api']==case['api'] and r['details']==detail
            assert r['candidate_digest']==sha(args) and r['schema_digest']==sha(case['schema'])
            assert r['positive']==(mu=='gold')==(args==case['args'])
            schema=(sorted(args)==sorted(case['schema']) and all(type(v).__name__==case['schema'][k] for k,v in args.items()))
            if mu=='foreign':
                donor=donors[detail['donor_key']];assert donor['group']!=case['group']
                assert args[detail['field']]==donor['args'][detail['donor_field']] and schema
            if mu=='swap':
                k,j=detail;assert args[k]==case['args'][j] and args[j]==case['args'][k] and schema
            if mu in ('drop','type'):assert not schema
            for p in POLICIES:
                if p=='schema':expected=schema
                else:
                    anchor=p=='anchored_users'
                    lines=case['users' if anchor else p]
                    expected=schema and all(any(check(s,v,k if anchor else None) for s in lines) for k,v in args.items())
                assert r['predictions'][p]==expected
                totals[p,mu]+=expected
    assert expected_total==len(rows)
    report=json.loads((out/'report.json').read_text());assert counts==report['counts']
    for p in POLICIES:
        for mu,s in report['policies'][p]['strata'].items():
            assert s['total']==sum(r['mutation']==mu for r in rows) and s['accepted']==totals[p,mu]
    result=dict(verified_candidates=len(rows),verified_decisions=len(rows)*len(POLICIES),donor_groups=len(dev),test_groups=len(test))
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args();audit(a.source,a.output)
