"""Post-run descriptive check of the downstream fault readouts, not an adoption gate."""
import argparse,functools,json,operator
from pathlib import Path
def replay(out):
    rows=[json.loads(l) for l in (out/'rows.jsonl').read_text().splitlines()]
    for c in rows:
        a,b,z=c['faults'][0]
        d={i:64 for i in range(c['n'])};d[a]=0
        for _ in range(c['n']-1):
            prev=d.copy()
            for k,i,j in c['body']:
                if k==1:d[j]=min(d[j],prev[i]+1)
        assert b==d[c['n']-1]
        for f in c['faults'][:2]:
            assert f[-1]==functools.reduce(operator.xor,c['prefix']+[int(b) for b in f'{f[1]:07b}'])
    r={'hidden_by_site':[sum(c['faults'][i][-1]==c['truth'][-1] for c in rows) for i in range(3)],
       'downstream_readouts_verified':3*len(rows)}
    (out/'fault_replay.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n');print(r)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);replay(p.parse_args().output)
