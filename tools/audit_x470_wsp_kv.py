"""Independent pointer powering, trace and mutation audit; no neural imports."""
import argparse,gzip,hashlib,json,time
from pathlib import Path
from collections import Counter
def power(f,depth,i):
    # Independent exponentiation via function composition, rather than
    # the primary's per-hop list iteration.
    p=f[:];a=i
    while depth:
        if depth&1:a=p[a]
        p=[p[x] for x in p];depth>>=1
    return a
def verify(x):
    f=x['f'];q=x['queries'];n=x['n'];mode=x['mode']
    expected={'frozen':list(range(1,33)),'refresh':[1,2,4,8,16,32],
              'hybrid':[1,2,4,8,12,16,20,24,28,32]}[mode]
    assert len(f)==n and all(type(a)==int and 0<=a<n for a in f)
    assert [t[0] for t in x['trace']]==expected
    assert [t[0] for t in x['banks']]==({'frozen':[],'refresh':[1,2,4,8,16,32],'hybrid':[1,2,4]}[mode])
    for depth,actual in x['banks']:
        if actual!=[power(f,depth,i) for i in range(n)]:raise ValueError('incorrect full bank')
    for depth,actual in x['trace']:
        if actual!=[power(f,depth,i) for i in q]:raise ValueError('incorrect trajectory')
def main(folder):
    t=time.process_time();raw=gzip.decompress((folder/'receipts.json.gz').read_bytes())
    report=json.loads((folder/'score.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==report['sha256']
    rows=[json.loads(x) for x in raw.splitlines()];assert len(rows)==1080
    by=Counter();identities=set()
    for x in rows:
        verify(x);k=(x['id'],tuple(x['queries']),x['dtype'],x['mode'])
        assert k not in identities;identities.add(k);by[x['id']]+=1
    assert len(by)==60 and all(x==18 for x in by.values())
    # Deliberately corrupt an intermediate and a terminal result; preserve valid one-hot indices.
    import copy
    failed=0
    for ix in (1,-1):
        x=copy.deepcopy(rows[0]);x['trace'][ix][1][0]=(x['trace'][ix][1][0]+1)%x['n']
        try:verify(x)
        except ValueError:failed+=1
    x=copy.deepcopy(next(x for x in rows if x['mode']=='refresh'));x['banks'][1][1][3]=(x['banks'][1][1][3]+1)%x['n']
    try:verify(x)
    except ValueError:failed+=1
    assert failed==3
    print(json.dumps(dict(rows=len(rows),trajectory_checks=sum(len(x['trace']) for x in rows),queries=sum(len(x['queries']) for x in rows),bank_checks=sum(len(x['banks']) for x in rows),corruptions_rejected=failed,sha256=report['sha256'],cpu_s=time.process_time()-t)))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);main(p.parse_args().folder)
