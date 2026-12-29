"""Verify complete retrospective receipt coverage, exact panels and corruptions."""
import argparse,collections,copy,gzip,hashlib,json,time
from pathlib import Path
from audit_x471_compact_address import verify
def main(folder):
    t=time.process_time()
    raw=gzip.decompress((folder/'diagnostic-receipts.json.gz').read_bytes())
    score=json.loads((folder/'diagnostic-score.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==score['sha256']
    rows=[json.loads(line) for line in raw.splitlines()]
    counts=collections.Counter();ids=set();graphs={};exact=0;fail=0
    for x in rows:
        k=(x['id'],x['cohort'],x['mode'],x['variant'])
        assert k not in ids;ids.add(k);counts[x['id']]+=1
        assert graphs.setdefault(x['id'],x['f'])==x['f']
        if x['status']=='exact':verify(x);exact+=1
        else:
            assert x['status']=='strict_state_failure'
            assert x['diagnostic']['bad_coordinates']>0
            assert any(v not in (-1,1) for v in x['diagnostic']['sample'])
            fail+=1
    assert len(rows)==648 and len(counts)==24
    assert all(v==(36 if int(k.split('-')[0])<=64 else 18) for k,v in counts.items())
    assert exact==score['exact'] and fail==score['failed']
    misses=0
    for kind,i in [('trace',1),('trace',-1),('banks',1)]:
        x=copy.deepcopy(next(x for x in rows if x['status']=='exact' and x['mode']=='refresh'))
        x[kind][i][1]='0'*64
        try:verify(x)
        except ValueError:misses+=1
    assert misses==3
    print(json.dumps(dict(rows=len(rows),exact=exact,fail=fail,corruptions_rejected=misses,
        check='Independent integer powering for accepted panels; failure diagnostics checked for nonbinary value, not neural replay',
        cpu_s=time.process_time()-t)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);main(p.parse_args().folder)
