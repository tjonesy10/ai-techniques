"""Independent integer powering, coverage, consistency and corruption checks."""
import collections,copy,gzip,hashlib,json,sys,time
from pathlib import Path
from tools.audit_x471_compact_address import verify

def read(folder,n,old=None):
    raw=gzip.decompress((folder/'receipts.json.gz').read_bytes())
    score=json.loads((folder/'score.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==score['sha256']
    rows=[json.loads(x) for x in raw.splitlines()]
    assert len(rows)==n
    key=lambda r:(r['id'],r['cohort'],r['mode'],r['variant'])
    idx={key(r):r for r in rows};assert len(idx)==n
    graph={};counts=collections.Counter();exact=[r for r in rows if r['status']=='exact']
    for r in rows:
        assert graph.setdefault(r['id'],r['f'])==r['f'];counts[r['id']]+=1
        if r['status']=='exact':verify(r)
    assert len(graph)==24
    assert all(v==(36 if int(k.split('-')[0])<=(64 if old else 128) else (18 if old else 27)) for k,v in counts.items())
    assert len(exact)==score['exact'];assert n-len(exact)==score['failed']
    if old:
        before=[json.loads(x) for x in gzip.decompress(old.read_bytes()).splitlines()]
        assert len(before)==n and {key(r) for r in before}==set(idx)
        for r in before:
            b=idx[key(r)];assert r['f']==b['f'] and r['q']==b['q']
            if r['status']=='exact' and b['status']=='exact':assert r['trace']==b['trace'] and r['banks']==b['banks']
        recovered=sum(r['status']!='exact' and idx[key(r)]['status']=='exact' for r in before)
    else:recovered=None
    pairs=0
    for r in exact:
        if r['variant']=='bits32-full':
            t=idx[(*key(r)[:-1],'bits32-tile')]
            if t['status']=='exact':assert r['trace']==t['trace'] and r['banks']==t['banks'];pairs+=1
    assert score['query_panels']==sum(len(r['trace']) for r in exact)
    assert score['bank_panels']==sum(len(r['banks']) for r in exact)
    assert score['terminal_predictions']==sum(len(r['q']) for r in exact)
    controls=0
    for typ,ix in [('trace',1),('trace',-1),('banks',1)]:
        x=copy.deepcopy(next(x for x in exact if x['mode']=='refresh'));x[typ][ix][1]='0'*64
        try:verify(x)
        except ValueError:controls+=1
    assert controls==3
    return dict(rows=n,exact=len(exact),recovered_prior_failures=recovered,full_tile_matches=pairs,graphs=list(graph),corruptions_rejected=controls,sha256=score['sha256'])
if __name__=='__main__':
    t=time.process_time();old=read(Path(sys.argv[1]),648,Path('runs/X471-heldout-001/diagnostic-receipts.json.gz'));fresh=read(Path(sys.argv[2]),756)
    assert not set(old['graphs'])&set(fresh['graphs'])
    print(json.dumps(dict(retrospective=old,fresh=fresh,cpu_s=time.process_time()-t),indent=2))
