"""Separate literal source-probe oracle; no imports from candidate."""
import hashlib, json, math, pathlib, sys
from collections import Counter
ROOT=pathlib.Path(__file__).resolve().parents[1]
pack=ROOT/'fixtures/x489'
def load(f):return json.loads(f.read_text())
gold={r['family']:r['expected'] for r in load(pack/'reference.json')}
cases={r['id']:r for r in load(pack/'histories.json')}
catalog={r['family']:r for r in load(pack/'sources.json')}
p,r=map(lambda x:load(pathlib.Path(x)),sys.argv[1:3])
def h(x):return hashlib.sha256(json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode()).hexdigest()
assert p['digest']==r['digest']==h(p['result'])==h(r['result'])
data=p['result']; assert len(data['contracts'])==35 and len(gold)==len(catalog)==5
assert len(cases)==35
assert all('typed_events' not in c for c in cases.values())
assert {x['id'] for x in load(pack/'events.json')}==set(cases)
assert len({x['id'] for x in data['contracts']})==35
stats={arm:Counter() for arm in ('latest','first','ledger')}
by_path={arm:Counter() for arm in stats}
families={arm:{} for arm in stats}
expected_controls={'scope','source','seq','key','before','schema'}
for row in data['contracts']:
    c=cases[row['id']]; fam=c['family']; expected=gold[fam]
    assert c['source']==catalog[fam]['head']
    assert set(row['rejected'])==expected_controls and len(row['rejected'])==6
    for arm in stats:
        actual=row[arm]
        assert set(actual)<=set(expected)
        right=sum(actual.get(k)==v for k,v in expected.items())
        wrong=sum(k in actual and actual[k]!=v for k,v in expected.items())
        missing=len(expected)-right-wrong
        stats[arm].update(correct_slots=right,wrong_slots=wrong,missing_slots=missing,exact=int(actual==expected))
        path=row['id'].split('/')[-1]
        by_path[arm][path]+=int(actual==expected)
        families[arm].setdefault(fam,{})[path]=actual==expected
assert stats['ledger']['exact']==35
# Independently use literal ranges and formulas, not AST candidate internals.
obs=Counter();seen=set()
for ver,name,opt,x,got in data['actual']:
    key=(ver,name,opt,x);assert key not in seen;seen.add(key)
    assert ver in ('base','head') and name in ('normalize_dow','normalize_hod') and type(opt) is bool and -32<=x<=55
    hi=6 if name=='normalize_dow' else 23
    valid=0<=x<=hi
    if not valid and ver=='head':want=['error','ValueError']
    elif not valid and not opt:want=['error','AssertionError']
    else:want=['value',2*x/hi-1]
    assert got[0]==want[0] and (got[1]==want[1] if want[0]=='error' else math.isclose(got[1],want[1],abs_tol=1e-14))
    obs[(ver,'optimized' if opt else 'normal',str(got[0]),str(got[1]) if got[0]=='error' else ('valid' if valid else 'invalid'))]+=1
assert len(seen)==704
assert set(data['source_controls'])=={'base-digest','head-digest','unsupported-ast'}
for fam,cat in catalog.items():
    assert cat['source_files'] and len(cat['base'])==len(cat['head'])==len(cat['merged'])==40
    assert set(cat['options'])==set(gold[fam])
    assert len({tuple(x['history']) for x in cases.values() if x['family']==fam})==7
cpv={arm:sum(paths['direct'] and not all(paths.values()) for paths in f.values()) for arm,f in families.items()}
print(json.dumps({'stats':stats,'by_path':by_path,'per_family_any_path_violation':cpv,'mutations_rejected':210,'actual_observations':len(seen),'actual_summary':{'/'.join(k):v for k,v in obs.items()},'source_controls':3,'digest':p['digest']},indent=2,sort_keys=True))
