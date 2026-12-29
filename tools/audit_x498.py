"""Audit actual raw route proposals and reconstructed revision receipt counts."""
import collections,json,sys
from pathlib import Path
p=Path(sys.argv[1]);source={r['id']:r for r in json.loads((p/'source-index.json').read_text())}
assert len(source)==32 and len({(r['k'],r['operand_sha256']) for r in source.values()})==32
valid={'bool','math','bracket','sort','hold'}
actual={}
for d in (1,2):
    m={}
    for line in (p/f'dory-{d}.tsv').read_text().splitlines():
        f=line.split('\t')
        if f[0]=='LOAD':
            continue
        assert len(f)==7 and f[0] in source and f[0] not in m and int(f[1])>0 and int(f[3])>=0
        route=None
        if f[4]=='brace':
            try:
                obj=json.loads(bytes.fromhex(f[2]))
                if type(obj)==dict and set(obj)=={'route'} and obj['route'] in valid:route=obj['route']
            except (ValueError,TypeError):pass
        m[f[0]]=route
    actual[f'dory{d}']=m
summary=json.loads((p/'summary.json').read_text())
totals=collections.defaultdict(collections.Counter);seen=set()
for r in map(json.loads,(p/'receipts.jsonl').read_text().splitlines()):
    arm,ident,rev=r['arm'],r['id'],r['revision'];key=(arm,ident,rev)
    assert key not in seen and ident in source and rev in (1,2);seen.add(key)
    truth=source[ident]['truth']
    assert r['truth']==(truth if rev==1 or truth in {'bool','math'} else 'hold')
    if arm in actual:assert r['route']==actual[arm].get(ident)
    assert r['asked']==r['applicable'] and (not r['release'] or r['asked'])
    assert not r['correct'] or (r['release'] and r['route']==r['truth'] and r['truth']!='hold')
    t=totals[arm];t['requests']+=1;t['eligible']+=r['truth']!='hold';t['confirmations']+=r['asked'];t['applicable_wrong']+=r['applicable'] and not r['correct'];t['correct']+=r['correct'];t['wrong_release']+=r['release'] and not r['correct'];t['missed']+=r['truth']!='hold' and not r['correct']
    if rev==1:
        t['proposal_correct']+=r['route']==truth;t['proposal_wrong']+=r['route'] is not None and r['route'] not in ('hold',truth);t['proposal_missing']+=r['route'] is None
assert len(seen)==320
for a,t in totals.items():assert all(summary['metrics'][a][k]==v for k,v in t.items())
for a,m in actual.items():assert summary['model_meta'][a]['actual_generations']==len(m) and summary['model_meta'][a]['valid']==sum(v is not None for v in m.values())
print(json.dumps({'receipt_rows':len(seen),'source_rows':len(source),'actual_counts':{a:len(m) for a,m in actual.items()},'recount':totals},indent=2))
