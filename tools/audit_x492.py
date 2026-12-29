"""Independent row and label recount/sequence accumulator cross-check."""
from pathlib import Path
import collections, hashlib, json, sys, re, unicodedata
import numpy as np
import pyarrow.parquet as pq
from x492_representation import base, order, recurrent_pairs, HASHES

def main():
    source,out=map(Path,sys.argv[1:3]);s=json.loads((out/'summary.json').read_text())
    p=source/'test.parquet'
    assert hashlib.sha256(p.read_bytes()).hexdigest()==HASHES['test']
    rows=pq.read_table(p).to_pylist();rc=[json.loads(x) for x in (out/'receipts.jsonl').read_text().splitlines()]
    assert len(rows)==len(rc)==8000 and len(set(x['id'] for x in rc))==8000
    keys=collections.defaultdict(collections.Counter);coarse=collections.defaultdict(collections.Counter);counts={k:collections.Counter() for k in s['metrics']};we={k:np.array(v) for k,v in s['weights'].items()}
    assert hashlib.sha256(we['base'].tobytes()).hexdigest()==s['base_weight_sha256']
    for r,z in zip(rows,rc):
        assert r['id']==z['id']
        norm=lambda v:re.findall(r'\w+|[^\w\s]',unicodedata.normalize('NFKC',v).casefold())
        a,b=map(norm,(r['sentence1'],r['sentence2']))
        for seq in (a,b):
            assert recurrent_pairs(seq)==collections.Counter(zip(seq,seq[1:]))
        gate=sorted(a)==sorted(b);assert gate==z['gate']
        keys[tuple(sorted((tuple(sorted(a)),tuple(sorted(b)))))][r['label']]+=1
        vb,gb,_=base(a,b);va,ga,_=base(b,a);oo=order(a,b);orv=order(b,a);assert vb==va and gb==ga==gate and oo==orv
        coarse[tuple(vb)][r['label']]+=1
        expected=float(np.dot(vb,we['base']))
        assert abs(expected-z['base'])<1e-12
        assert abs(expected+(float(np.dot(oo,we['patch'])) if gate else 0)-z['patch'])<1e-12
        assert abs(float(np.dot(vb+oo,we['joint']))-z['joint'])<1e-12
        if not gate:assert z['base']==z['patch']
        for k in counts:
            score=z[k]>=0 if k!='majority' else z[k]
            correct=score==bool(r['label']);c=counts[k];c['n']+=1;c['correct']+=correct;key='equal' if gate else 'other';c[key+'_n']+=1;c[key+'_correct']+=correct
    for k,c in counts.items():assert dict(c)==s['metrics'][k]
    for groups,name in ((keys,'exact_collision'),(coarse,'scalar_collision')):
        mixed=[c for c in groups.values() if len(c)>1]
        expected={'groups':len(groups),'mixed_groups':len(mixed),'mixed_rows':sum(sum(c.values()) for c in mixed),'minimum_errors':sum(min(c.values()) for c in mixed)}
        assert expected==s[name]
    m=s['metrics'];b,p,j=m['base'],m['patch'],m['joint']
    gates=[True,s['exact_collision']['mixed_groups']>0,b['equal_n']>=100 and p['equal_correct']-b['equal_correct']>=.05*b['equal_n'],p['correct']>b['correct'] and s['outside_exact'],j['correct']-b['correct']>=.05*b['n'] and j['other_correct']-b['other_correct']>=-.02*b['other_n'],s['gate_cpu_per_correct_ratio']<=2]
    (out/'audit.json').write_text(json.dumps({'rows':len(rows),'adjacency_checks':16000,'pair_swap_checks':8000,'recount':True,'gates':gates,'adopt':all(gates)},indent=2)+'\n')
if __name__=='__main__':main()
