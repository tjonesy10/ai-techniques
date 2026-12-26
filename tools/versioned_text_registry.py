"""X123 metadata-only version history evaluation."""
import argparse,gzip,hashlib,json,resource,time
from pathlib import Path
VERSIONS={
'v3.20':'98ae79cfe6e163b323a63d8ab0ed5caca1862fe5f717a301150274ccb971d35d',
'v3.21':'edcce357861559fe8c63877e55dbf4b070565e410812cac83b5ded53a628c68e',
'v3.22':'b4a436c1b6e713e571fc6cddf42986e95f6c4f37d59d2eb6207e6e7013e8eeff',
'v3.23':'2eb4b4253ada6af3f24c72e9d716ff0ab5ddb8f8a58c3cb3e2708b69a50f144b',
'v3.24.0':'2455d63fb9bcc1eef49bad9fe5bd78e3dd3c2e71c31999f403fe738cdc67cae2',
'v3.25.0':'22cfe1da6dc1c2751373651f8d2ebfdd97ea5e1039730733cdfb9d168734a898',
'v3.26.0':'1a220bf78a5e9de811e1f45efba0bdf0f72454ac05ef84c035e2dbb540496d80'}
FIELDS=('name','isDeprecatedLicenseId','isOsiApproved','isFsfLibre')
QUESTIONS=('listed',)+FIELDS
PREDS=tuple(('name',s) for s in ('gnu','apache','bsd','microsoft','open','public','license'))+tuple((k,True) for k in FIELDS[1:])
ARMS=('stale','full','row','field')

def read(assets):
    result=[]
    for v,h in VERSIONS.items():
        b=(assets/(v+'.json')).read_bytes();assert hashlib.sha256(b).hexdigest()==h
        doc=json.loads(b);assert doc['licenseListVersion']==v[1:]
        items=doc['licenses'];d={r['licenseId']:{f:r[f] for f in FIELDS if f in r} for r in items}
        assert len(d)==len(items)
        result.append(d)
    return result

def answer(rows,k,field):
    if field=='listed':return [2,k in rows]
    if k not in rows:return [0]
    if field not in rows[k]:return [1]
    return [2,rows[k][field]]

def matches(row,pred):
    f,t=pred
    if f=='name':return isinstance(row.get(f),str) and t in row[f].lower()
    return row.get(f) is True

def arm_run(arm,ids,versions):
    cache={};sets=[set() for p in PREDS];history=[];costs=[];prev={}
    for vi,rows in enumerate(versions):
        counts=[0,0,0,0] # id eval, predicate eval, row compare, field compare
        if vi==0 or arm=='full':
            for k in ids:
                for f in QUESTIONS:cache[k,f]=answer(rows,k,f);counts[0]+=1
            sets=[{k for k,r in rows.items() if matches(r,p)} for p in PREDS];counts[1]=len(rows)*len(PREDS)
        elif arm in ('row','field'):
            modified=[];fields={}
            for k in ids:
                counts[2]+=1
                if prev.get(k)==rows.get(k):continue
                modified.append(k)
                if arm=='row':newfields=QUESTIONS
                else:
                    counts[3]+=len(QUESTIONS)
                    newfields=[f for f in QUESTIONS if answer(prev,k,f)!=answer(rows,k,f)]
                fields[k]=newfields
                for f in newfields:
                    cache[k,f]=answer(rows,k,f);counts[0]+=1
            if arm=='row' and modified:
                sets=[{k for k,r in rows.items() if matches(r,p)} for p in PREDS];counts[1]=len(rows)*len(PREDS)
            elif arm=='field':
                for k in modified:
                    for j,p in enumerate(PREDS):
                        if p[0] not in fields[k]:continue
                        if k in rows:
                            counts[1]+=1
                            if matches(rows[k],p):sets[j].add(k)
                            else:sets[j].discard(k)
                        else:sets[j].discard(k)
        history.append([[cache[k,f] for k in ids for f in QUESTIONS],[sorted(s) for s in sets]])
        costs.append(counts);prev=rows
    return history,costs

def archive(snapshots):
    full=[];delta=[];prev={}
    for v,rows in zip(VERSIONS,snapshots):
        full.append([v,rows])
        edits=[]
        for k in sorted(set(prev)|set(rows)):
            if k not in prev:edits.append(['add',k,rows[k]])
            elif k not in rows:edits.append(['delete',k])
            elif rows[k]!=prev[k]:
                change={f:rows[k][f] for f in FIELDS if f in rows[k] and (f not in prev[k] or rows[k][f]!=prev[k][f])}
                drop=[f for f in FIELDS if f not in rows[k] and f in prev[k]]
                edits.append(['patch',k,change,drop])
        delta.append([v,edits]);prev=rows
    replay={};restored=[]
    for v,edits in delta:
        for edit in edits:
            op,k,*args=edit
            if op=='add':replay[k]=args[0].copy()
            elif op=='delete':del replay[k]
            else:
                replay[k].update(args[0])
                for f in args[1]:del replay[k][f]
        restored.append({k:r.copy() for k,r in replay.items()})
    assert restored==snapshots
    return full,delta,restored

def pack(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def run(assets,out):
    start=time.perf_counter()
    snapshots=read(assets);parse_s=time.perf_counter()-start
    ids=sorted(set().union(*[set(s) for s in snapshots]))
    receipts={};costs={};timings={}
    for arm in ARMS:
        t=time.perf_counter();receipts[arm],costs[arm]=arm_run(arm,ids,snapshots);timings[arm]=time.perf_counter()-t
    t=time.perf_counter();full,delta,replayed=archive(snapshots)
    historical=arm_run('full',ids,replayed)[0]
    sizes={}
    for name,val in [('full',full),('delta',delta)]:
        raw=pack(val);sizes[name]=[len(raw),len(gzip.compress(raw,mtime=0))]
    archive_s=time.perf_counter()-t
    out.mkdir(parents=True,exist_ok=True)
    result={'ids':ids,'answers':receipts,'costs':costs,'delta':delta,'sizes':sizes,'historical':historical}
    (out/'receipt.json').write_bytes(pack(result))
    (out/'timing.json').write_text(json.dumps({'parse_s':parse_s,'arm_s':timings,'archive_s':archive_s,'elapsed_s':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
    print('IDs',len(ids),'releases',len(snapshots),flush=True)
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('assets',type=Path);a.add_argument('out',type=Path);p=a.parse_args();run(p.assets,p.out)
