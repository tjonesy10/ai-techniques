"""Independent in-memory source replay and measured stream comparison."""
import hashlib
import json
import statistics
import sys
from pathlib import Path
from tools.x511_journal import fixture, GROUPS
from tools.x512_durable import SEEDS

def reference(seed):
    initial, selectors, operations=fixture(seed)
    state={r[0]:list(r) for r in initial}
    selectors={i:[g,r] for i,g,r in selectors}
    previous=None
    for stage, edits in enumerate(operations):
        edits=list(edits)
        if stage in (3,5):
            edits.append(('rev',edits[0][1]))
        for kind,i,*args in edits:
            if kind=='selector':
                selectors[i]=[args[0],selectors[i][1]+1]
            elif kind=='insert':
                state[i]=[i,*args,1,1]
            elif kind=='delete':
                del state[i]
            else:
                row=state[i]
                if kind=='amount':row[2]+=args[0]
                elif kind=='move':row[1]=args[0]
                elif kind=='access':row[4]=args[0]
                row[3]+=1
        groups=[[] for _ in range(GROUPS)]
        for row in sorted(state.values()):groups[row[1]].append(row)
        values=[]
        for rows in groups:
            numbers=[r[2] for r in rows]
            value=[len(rows),sum(numbers),statistics.median_low(numbers)] if rows and all(r[4]==1 for r in rows) else None
            values.append([hashlib.sha256(json.dumps(rows,separators=(',',':')).encode()).hexdigest(),value])
        expected=[[seed,stage,i,g,r,*values[g]] for i,(g,r) in sorted(selectors.items())]
        unsafe=sum(row[-1] is None and previous[row[3]][-1] is not None for row in expected) if stage==3 else 0
        yield expected,unsafe
        previous=values

def audit(clean,repeat,crash):
    clean,repeat,crash=map(Path,(clean,repeat,crash))
    expected=[];unsafe=0
    for seed in SEEDS:
        for rows,n in reference(seed):
            expected.extend(rows);unsafe+=n
    exact={};wrong={};hashes={};controls={};all_checks=True
    for name,folder,arms in [('clean',clean,('direct','journal','dirty')),('repeat',repeat,('direct','journal','dirty')),('crash',crash,('journal','dirty'))]:
        for arm in arms:
            key=f'{name}/{arm}'
            raw=(folder/f'{arm}.jsonl').read_bytes()
            got=[json.loads(line) for line in raw.splitlines()]
            assert len(got)==len(expected)
            exact[key]=sum(a==b for a,b in zip(got,expected))
            wrong[key]=sum(a!=b and (a[-1] is not None or b[-1] is not None) for a,b in zip(got,expected))
            hashes[key]=hashlib.sha256(raw).hexdigest()
            for seed,stage,kind,ok in json.loads((folder/f'{arm}-checks.json').read_text()):
                controls[kind]=controls.get(kind,0)+int(ok);all_checks &= ok
    t=json.loads((clean/'timing.json').read_text())
    gates=[len(expected)==9216 and all(x==9216 for x in exact.values()),not any(wrong.values()),
        all_checks and controls==dict(source_rollback=24,exit=72,precommit=48,committed=24,idempotent=24),
        t['dirty']['source_rows']<=.7*t['direct']['source_rows'] and t['dirty']['max_final_invalidation_rows']<=t['journal']['max_final_invalidation_rows'],
        t['dirty']['cpu']<=.8*t['direct']['cpu'] and t['dirty']['cpu']<=1.1*t['journal']['cpu'],
        len(set(hashes.values()))==1 and unsafe>0]
    return dict(exact=exact,wrong=wrong,controls=controls,all_checks=all_checks,hashes=hashes,
                unsafe_stale_releases=unsafe,gates=gates)

if __name__=='__main__':
    print(json.dumps(audit(*sys.argv[1:]),indent=2))
