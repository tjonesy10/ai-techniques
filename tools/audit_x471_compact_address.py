"""Independent integer composition oracle for all digest panels."""
import argparse, collections, copy, gzip, hashlib, json, struct, time
from pathlib import Path

def verify(x):
    n=x['n'];f=x['f'];q=x['q'];mode=x['mode']
    assert len(f)==n and all(type(i)==int and 0<=i<n for i in f)
    assert len(set(q))==len(q) and all(0<=i<n for i in q)
    expected={'frozen':list(range(1,33)),'hybrid':[1,2,4,8,12,16,20,24,28,32],'refresh':[1,2,4,8,16,32]}[mode]
    expected_banks={'frozen':[],'hybrid':[1,2,4],'refresh':[1,2,4,8,16,32]}[mode]
    assert x['calls']==len(expected)-1
    assert [p[0] for p in x['trace']]==expected and [p[0] for p in x['banks']]==expected_banks
    # Entire function f^k via exponentiation from identity, then select queries.
    def panel(k,ids):
        acc=list(range(n));base=f[:]
        while k:
            if k&1:acc=[base[i] for i in acc]
            base=[base[i] for i in base];k>>=1
        vals=[acc[i] for i in ids]
        return hashlib.sha256(struct.pack('<'+'I'*len(vals),*vals)).hexdigest()
    for depth,h in x['trace']:
        if h!=panel(depth,q):raise ValueError('query mismatch')
    for depth,h in x['banks']:
        if h!=panel(depth,range(n)):raise ValueError('bank mismatch')

def main(folder):
    t=time.process_time();raw=gzip.decompress((folder/'receipts.json.gz').read_bytes())
    score=json.loads((folder/'score.json').read_text());assert hashlib.sha256(raw).hexdigest()==score['sha256']
    rows=[json.loads(line) for line in raw.splitlines()];assert len(rows)==648
    counts=collections.Counter();seen=set();graph={}
    for x in rows:
        key=(x['id'],x['cohort'],x['mode'],x['variant']);assert key not in seen;seen.add(key)
        counts[x['id']]+=1;assert graph.setdefault(x['id'],x['f'])==x['f'];verify(x)
    assert len(counts)==24 and all(v==(36 if int(k.split('-')[0])<=64 else 18) for k,v in counts.items())
    rejected=0
    for typ,ix in [('trace',1),('trace',-1),('banks',1)]:
        x=copy.deepcopy(next(x for x in rows if x['mode']=='refresh'))
        x[typ][ix][1]='0'*64
        try:verify(x)
        except ValueError:rejected+=1
    assert rejected==3
    print(json.dumps(dict(rows=len(rows),query_panels=sum(len(x['trace']) for x in rows),
        bank_panels=sum(len(x['banks']) for x in rows),terminal_predictions=sum(len(x['q']) for x in rows),
        corruptions_rejected=rejected,cpu_s=time.process_time()-t,sha256=score['sha256'])))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('folder',type=Path);main(p.parse_args().folder)
