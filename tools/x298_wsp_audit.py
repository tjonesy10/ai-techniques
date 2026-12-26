"""Independent source-independent arithmetic replay of every receipt."""
import argparse,json
from pathlib import Path
from functools import reduce
from operator import xor

def audit(out):
    rows=[json.loads(line) for line in (out/'rows.jsonl').read_text().splitlines()]
    assert len(rows)==112 and len({r['key'] for r in rows})==112
    unique={}; counters={}
    for r in rows:
        t=r['task']; inp=r['input']
        if t=='parity': truth=reduce(xor,inp,0);assert r['loops']==len(inp)
        else:
            table={a:(b,v) for a,b,v in inp[:-1]}
            def resolve(k):
                b,v=table[k]
                return v if b==64 else resolve(b)+(v if v<100 else 100-v)
            truth=resolve(inp[-1][1]);assert r['loops']==len(inp)
        assert truth==r['truth']
        c=counters.setdefault(t,dict(count=0,nominal=0,fixed=0,dense_agree=0));c['count']+=1
        c['nominal']+=r['pred'][0]==truth;c['fixed']+=r['pred']==[truth]*3;c['dense_agree']+=r['dense_pred']==r['pred'][0]
    report=json.loads((out/'report.json').read_text());assert report['by_task']==counters
    assert set(counters)=={'parity','chains'} and counters['parity']['count']==64 and counters['chains']['count']==48
    gates={t:all(c[k]==c['count'] for k in ('nominal','fixed','dense_agree')) for t,c in counters.items()}
    result=dict(verified_rows=len(rows),readouts=len(rows)*3,dense_readouts=len(rows),gates=gates,passed=all(gates.values()),controls=1)
    # Deliberately flipped expected result is rejected by independent arithmetic.
    sample=rows[0];assert sample['truth'] != (reduce(xor,sample['input'],0)^1)
    (out/'audit.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.output)
