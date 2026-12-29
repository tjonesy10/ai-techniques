"""Separate full domain/gold and raw proposal recount."""
from pathlib import Path
import json,sys,itertools,re
ROOT=Path(__file__).resolve().parents[1]
def load(p):return json.loads((ROOT/p).read_text())
bank=json.loads(Path(sys.argv[1]).read_text());result=json.loads(Path(sys.argv[2]).read_text())
domain=[''.join(s) for n in range(6) for s in itertools.product('abc',repeat=n)]
assert domain==bank['domain'] and len(domain)==364
truth={
'prefix_ab':lambda s:bool(re.match('ab',s)),
'contains_ab':lambda s:bool(re.search('ab',s)),
'suffix_ab':lambda s:bool(re.search('ab$',s)),
'equals_ab':lambda s:bool(re.fullmatch('ab',s)),
'contains_a':lambda s:bool(re.search('a',s)),
'all_a':lambda s:bool(re.fullmatch('a+',s)),
'exact_two_a':lambda s:sum(c=='a' for c in s)==2,
'at_least_two_a':lambda s:sum(c=='a' for c in s)>=2}
checks=0
for n,f in truth.items():
    ref=[int(f(s)) for s in domain];assert ref==bank['oracles'][n]
    for d in ('float32','float16'):
        a=bank['bank'][n+'/'+d];assert a['truth']==ref;assert a['traces_exact']==364;checks+=len(ref)
g={}
pairs={'position':('prefix_ab','contains_ab'),'ending':('suffix_ab','equals_ab'),'letters':('contains_a','all_a'),'count':('exact_two_a','at_least_two_a')}
for k,(a,b) in pairs.items():
    g[k+'/left']=a;g[k+'/right']=b;g[k+'/missing']=g[k+'/conflict']='hold'
    assert bank['oracles'][a]!=bank['oracles'][b]
assert g==load('fixtures/x491/reference.json')
p={r['id']:r for r in load('fixtures/x491/prompts.json')};assert len(p)==40
lines={}
for l in (ROOT/'runs/X491-heldout-001/inputs.tsv').read_text().splitlines():
    i,a,b=l.split('\t');lines[i]=[bytes.fromhex(a).decode(),bytes.fromhex(b).decode()]
assert set(lines)==set(p)
for i,r in p.items():
    assert lines[i]==[r['prompt'],r['grammar']]
    assert set(r['mapping'].values())==set(pairs[r['case'].split('/')[0]])|{'hold'}
    if r['arm']=='named_flip':
        assert list(r['mapping'])[:2]==list(p[r['case']+'@named']['mapping'])[:2][::-1]
    raw=result['raw'].get(i);v=None
    if raw and raw['stop']=='brace':
        try:
            o=json.loads(raw['text'])
            if set(o)=={'rule'} and isinstance(o['rule'],str):v=r['mapping'].get(o['rule'])
        except (ValueError,TypeError):pass
    assert v==result['predictions'][i],i
for arm in ('named','opaque','named_flip'):
    rows=[(r['case'],result['predictions'][i]) for i,r in p.items() if r['arm']==arm]
    assert sum(g[i]==v for i,v in rows)==result['groups'][arm]['exact']
    assert sum(g[i]==v and v!='hold' for i,v in rows)==result['groups'][arm]['accepted']
    assert sum(g[i]=='hold' and v not in ('hold',None) for i,v in rows)==result['groups'][arm]['false_fill']
print(json.dumps(dict(independent_domain_checks=checks,verified_prompts=len(p),actual_rows=len(result['raw']),gold=len(g),recount=True),indent=2))
