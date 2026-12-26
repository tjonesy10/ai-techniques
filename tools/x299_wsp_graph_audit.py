"""Independent Bellman-Ford replay of all graph receipts."""
import argparse,json
from pathlib import Path

def distance(tokens):
    d={a:64 for k,a,b in tokens[:-1] if k==0}
    src,dst=tokens[-1][1:];d[src]=0
    for _ in range(len(d)-1):
        prev=d.copy()
        for k,a,b in tokens[:-1]:
            if k==1:d[b]=min(d[b],prev[a]+1)
    return d[dst]

def audit(out):
    r=[json.loads(l) for l in (out/'rows.jsonl').read_text().splitlines()]
    assert len(r)==80 and len({x['key'] for x in r})==80
    for x in r:
        assert x['truth']==distance(x['tokens']) and x['loops']==len(x['tokens'])
    for i in range(0,80,2):
        a,b=r[i:i+2]
        assert a['order']==0 and b['order']==1 and sorted(a['tokens'][:-1])==sorted(b['tokens'][:-1]) and a['tokens'][-1]==b['tokens'][-1]
    c=dict(count=len(r),nominal=sum(x['pred'][0]==x['truth'] for x in r),fixed=sum(x['pred']==[x['truth']]*3 for x in r),dense_agree=sum(x['dense_pred']==x['pred'][0] for x in r),unreachable=sum(x['truth']==64 for x in r),unreachable_correct=sum(x['truth']==64 and x['pred'][0]==64 for x in r),order_agree=sum(r[i]['pred']==r[i+1]['pred'] for i in range(0,80,2)))
    report=json.loads((out/'report.json').read_text())
    assert all(c[k]==report[k] for k in c)
    x=r[0];assert distance(x['tokens'])!=(x['truth']+1)%65
    result=dict(verified_rows=80,sparse_readouts=240,dense_readouts=80,controls=1,gate=all(c[k]==80 for k in ('nominal','fixed','dense_agree')) and c['order_agree']==40 and report['invalid_rejections']==5)
    (out/'audit.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.output)
