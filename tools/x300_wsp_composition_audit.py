"""Independent topological, Bellman-Ford and XOR audit of every composition receipt."""
import argparse,json,functools,operator
from pathlib import Path

def calculate(c):
    values={}
    remaining={a:(b,x) for a,b,x in c['chain'][:-1]}
    while remaining:
        ready=[a for a,(b,x) in remaining.items() if b==64 or b in values]
        assert ready
        for a in ready:
            b,x=remaining.pop(a)
            values[a]=x if b==64 else values[b]+(x if x<100 else 100-x)
            assert 0<=values[a]<100
    source=values[c['chain'][-1][1]]
    target=c['n']-1;dist={i:64 for i in range(c['n'])};dist[source]=0
    for _ in range(c['n']-1):
        old=dist.copy()
        for k,a,b in c['body']:
            if k==1:dist[b]=min(dist[b],old[a]+1)
    d=dist[target]
    return [source,d,functools.reduce(operator.xor,c['prefix']+[int(q) for q in f'{d:07b}'],0)]
def audit(out):
    rows=[json.loads(x) for x in (out/'rows.jsonl').read_text().splitlines()]
    assert len(rows)==48 and len({x['key'] for x in rows})==48
    for c in rows:
        t=calculate(c);assert t==c['truth']
        assert c['checked']==(c['clean']==t)
        a,b,z=c['faults']
        assert a[0]==(t[0]+1)%(c['n']-1)
        assert b[:2]==[t[0],(t[1]+1)%65]
        assert z==[t[0],t[1],1-t[2]]
        assert all(f!=t for f in c['faults'])
    metrics=dict(count=48,clean_final=sum(c['clean'][-1]==c['truth'][-1] for c in rows),clean_trace=sum(c['clean']==calculate(c) for c in rows),
      fault_count=144,hidden_final=sum(f[-1]==c['truth'][-1] for c in rows for f in c['faults']),accepted_fault_trace=sum(f==calculate(c) for c in rows for f in c['faults']))
    reported=json.loads((out/'report.json').read_text());assert all(reported[k]==v for k,v in metrics.items())
    c=rows[0];assert calculate(c)!=[c['truth'][0],c['truth'][1],1-c['truth'][2]]
    result=dict(verified_clean_rows=48,verified_fault_rows=144,controls=1,gate=metrics['clean_trace']==48 and metrics['accepted_fault_trace']==0 and metrics['hidden_final']>0)
    (out/'audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);audit(p.parse_args().output)
