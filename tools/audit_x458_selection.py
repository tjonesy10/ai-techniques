"""Retrospective check of exact query selection and constant receipts."""
import gzip
import json
from collections import Counter
from pathlib import Path
import sys

def audit(path):
    fs={f['index']:f for f in json.loads((path/'fixtures.json').read_text())}
    with gzip.open(path/'receipts.jsonl.gz','rt') as stream:
        rows=[json.loads(l) for l in stream]
    seen={}
    for r in rows:
        k=(r['index'],r['policy'])
        if k in seen:assert seen[k]==r['confirmed']
        seen[k]=r['confirmed']
    for (i,policy),queries in seen.items():
        f=fs[i];hist={}
        for s,a,t in f['observations']:hist.setdefault((s,a),set()).add(t)
        unresolved=set(map(tuple,f['passive_order']))
        assert unresolved=={(s,a) for s,row in enumerate(f['truth'])
                            for a in range(len(row)) if len(hist.get((s,a),()))!=1}
        for j,(s,a,t) in enumerate(queries):
            if policy in ('passive','complete'):
                assert [s,a]==f['passive_order'][j]
            elif policy=='active':
                counts=Counter()
                for seq in f['development']:
                    state=0
                    for x in seq:
                        if (state,x) in unresolved:
                            counts[state,x]+=1
                            break
                        state=next(iter(hist[state,x]))
                assert (s,a)==min(unresolved,key=lambda c:(-counts[c],c))
            unresolved.remove((s,a))
            hist[s,a]={t}
    assert len(seen)==144
    return dict(groups=len(seen),consistent_probe_receipts=True,query_selection_exact=True)

if __name__=='__main__':
    print(json.dumps(audit(Path(sys.argv[1])),indent=2))
