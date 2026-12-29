"""Retrospective coverage audit after X471's first strict state assertion failed.
Do not modify the numerical forward or accept an approximate state.
"""
import argparse,gzip,hashlib,json,time,resource
from pathlib import Path
import numpy as np
import x471_compact_address as x
from audit_x471_compact_address import verify

def main(out):
    start=time.process_time();out.mkdir(exist_ok=True,parents=True)
    original=x.read;bad={}
    def diagnostic(h,kind):
        try:return original(h,kind)
        except AssertionError:
            allowed=(h==1)|((h==-1) if kind=='signed' else (h==0))
            wrong=h[~allowed]
            bad.update(dtype=str(h.dtype),kind=kind,bad_coordinates=int(wrong.size),
                       sample=[float(v) for v in wrong[:8]])
            raise
    x.read=diagnostic
    rows=[];metrics={}
    for cid,f,q in x.cases():
        n=len(f);variants=['bits32-full','bits32-tile']+(['bits16-tile','onehot32-tile'] if n<=64 else [])
        for cohort,queries in [('one',q[:1]),('eight',q),('all',list(range(n)))]:
            for mode in ('frozen','hybrid','refresh'):
                for variant in variants:
                    base=dict(id=cid,n=n,f=f,q=queries,cohort=cohort,mode=mode,variant=variant)
                    k=f'{n}:{cohort}:{mode}:{variant}'
                    d=metrics.setdefault(k,dict(attempts=0,accepted=0,failed=0,failed_cpu=0.,prep=0.,forward=0.,
                        readback=0.,direct=0.,doubling=0.,margin=1.,workspace=0))
                    d['attempts']+=1;bad.clear();t=time.process_time()
                    try:z=x.solve(f,queries,mode,variant)
                    except AssertionError:
                        d['failed']+=1;d['failed_cpu']+=time.process_time()-t
                        rows.append(dict(**base,status='strict_state_failure',diagnostic=bad.copy()));continue
                    ref,a,b=x.baselines(f,queries,[p[0] for p in z['trace']])
                    assert ref==z['trace'];row=dict(**base,status='exact',trace=z['trace'],banks=z['banks'],calls=z['calls'])
                    verify(row);rows.append(row);d['accepted']+=1
                    for key in ('prep','forward','readback'):d[key]+=z[key]
                    d['direct']+=a;d['doubling']+=b;d['margin']=min(d['margin'],z['margin'])
                    for key in ('weights','bank','width','state','workspace'):d[key]=max(d.get(key,0),z[key])
    raw=''.join(json.dumps(r,sort_keys=True,separators=(',',':'))+'\n' for r in rows).encode()
    (out/'diagnostic-receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    exact=[r for r in rows if r['status']=='exact']
    report=dict(rows=len(rows),exact=len(exact),failed=len(rows)-len(exact),terminal_predictions=sum(len(r['q']) for r in exact),
                query_panels=sum(len(r['trace']) for r in exact),bank_panels=sum(len(r['banks']) for r in exact),
                metrics=metrics,collision=x.collision(),sha256=hashlib.sha256(raw).hexdigest(),cpu_s=time.process_time()-start,
                peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'diagnostic-score.json').write_text(json.dumps(report,indent=2)+'\n')
    print({k:v for k,v in report.items() if k!='metrics'})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);main(p.parse_args().out)
