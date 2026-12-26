"""X123 independent SQLite JSON source parser, SQL query and delta audit."""
import argparse,copy,gzip,hashlib,json,resource,sqlite3,time
from collections import Counter
from pathlib import Path
PINS=[
('v3.20','98ae79cfe6e163b323a63d8ab0ed5caca1862fe5f717a301150274ccb971d35d'),
('v3.21','edcce357861559fe8c63877e55dbf4b070565e410812cac83b5ded53a628c68e'),
('v3.22','b4a436c1b6e713e571fc6cddf42986e95f6c4f37d59d2eb6207e6e7013e8eeff'),
('v3.23','2eb4b4253ada6af3f24c72e9d716ff0ab5ddb8f8a58c3cb3e2708b69a50f144b'),
('v3.24.0','2455d63fb9bcc1eef49bad9fe5bd78e3dd3c2e71c31999f403fe738cdc67cae2'),
('v3.25.0','22cfe1da6dc1c2751373651f8d2ebfdd97ea5e1039730733cdfb9d168734a898'),
('v3.26.0','1a220bf78a5e9de811e1f45efba0bdf0f72454ac05ef84c035e2dbb540496d80')]
FIELDS=['name','isDeprecatedLicenseId','isOsiApproved','isFsfLibre']
TERMS=['gnu','apache','bsd','microsoft','open','public','license']
POLICIES=['stale','full','row','field']
def load_sql(path):
    db=sqlite3.connect(':memory:')
    db.execute('CREATE TABLE licenses (version INT,id TEXT,j TEXT,PRIMARY KEY(version,id))')
    for i,(v,h) in enumerate(PINS):
        raw=(path/(v+'.json')).read_bytes();assert hashlib.sha256(raw).hexdigest()==h
        assert db.execute("SELECT json_extract(?, '$.licenseListVersion')",(raw.decode(),)).fetchone()[0]==v[1:]
        db.execute("INSERT INTO licenses SELECT ?, json_extract(value,'$.licenseId'),value FROM json_each(?,'$.licenses')",(i,raw.decode()))
    ids=[x[0] for x in db.execute('SELECT DISTINCT id FROM licenses ORDER BY id')]
    db.execute('CREATE TABLE inventory(id TEXT PRIMARY KEY)');db.executemany('INSERT INTO inventory VALUES(?)',[(i,) for i in ids])
    maps=[];answers=[]
    for vi in range(len(PINS)):
        # SQL extracts presence and native value independently. No Python JSON decoding of source.
        cols=', '.join(f"json_type(l.j,'$.{k}'),json_extract(l.j,'$.{k}')" for k in FIELDS)
        rows=list(db.execute(f'SELECT i.id,l.id IS NOT NULL,{cols} FROM inventory i LEFT JOIN licenses l ON i.id=l.id AND l.version=? ORDER BY i.id',(vi,)))
        m={};result=[]
        for k,present,*fields in rows:
            result.append([2,bool(present)])
            if present:m[k]={}
            for j,f in enumerate(FIELDS):
                typ,val=fields[j*2:j*2+2]
                if not present:result.append([0])
                elif typ is None:result.append([1])
                else:
                    if typ in ('true','false'):val=bool(val)
                    result.append([2,val]);m[k][f]=val
        sets=[]
        for term in TERMS:
            sets.append([r[0] for r in db.execute("SELECT id FROM licenses WHERE version=? AND instr(lower(json_extract(j,'$.name')),?)>0 ORDER BY id",(vi,term))])
        for f in FIELDS[1:]:
            sets.append([r[0] for r in db.execute(f"SELECT id FROM licenses WHERE version=? AND json_type(j,'$.{f}')='true' ORDER BY id",(vi,))])
        maps.append(m);answers.append([result,sets])
    db.close()
    return ids,maps,answers

def encode(o):return json.dumps(o,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def verify(source,receipt):
    ids,maps,gold=source;assert receipt['ids']==ids
    errors={};costs={};valid={};change=[]
    for arm in POLICIES:
        e=[];cost=[];diffs=[]
        for i,truth in enumerate(gold):
            observed=receipt['answers'][arm][i]
            expected=gold[0] if arm=='stale' else truth
            assert observed==expected,'current answer'
            incorrect=sum(a!=b for a,b in zip(observed[0],truth[0]))+sum(a!=b for a,b in zip(observed[1],truth[1]))
            e.append(incorrect)
            if i==0 or arm=='full':c=[len(ids)*5,len(maps[i])*10,0,0]
            elif arm=='stale':c=[0,0,0,0]
            else:
                changed=[k for k in ids if maps[i-1].get(k)!=maps[i].get(k)]
                fields={k:[j for j in range(5) if gold[i-1][0][ids.index(k)*5+j]!=truth[0][ids.index(k)*5+j]] for k in changed}
                if arm=='row':c=[5*len(changed),len(maps[i])*10 if changed else 0,len(ids),0]
                else:
                    predicate_count=sum((7 if 1 in fs else 0)+sum(x in fs for x in (2,3,4)) for k,fs in fields.items() if k in maps[i])
                    c=[sum(map(len,fields.values())),predicate_count,len(ids),5*len(changed)]
            cost.append(c)
        assert receipt['costs'][arm]==cost,'cost counters'
        errors[arm]=e;costs[arm]=[sum(x) for x in zip(*cost)];valid[arm]=len(gold)*(len(ids)*5+10)-sum(e)
    # Independently verify minimal ordered delta path and replay distinct field absence.
    state={}
    assert len(receipt['delta'])==len(PINS)
    for i,(version,events) in enumerate(receipt['delta']):
        assert version==PINS[i][0],'history version'
        target=maps[i];expected_keys=sorted(k for k in state.keys()|target.keys() if state.get(k)!=target.get(k))
        assert [ev[1] for ev in events]==expected_keys,'delta keys'
        count=Counter()
        for event in events:
            op,k,*data=event;count[op]+=1
            if k not in state:
                assert op=='add' and data==[target[k]];state[k]=dict(data[0])
            elif k not in target:
                assert op=='delete' and not data;del state[k]
            else:
                old=state[k];new=target[k]
                changed={f:v for f,v in new.items() if f not in old or old[f]!=v};removed=[f for f in FIELDS if f in old and f not in new]
                assert op=='patch' and data==[changed,removed],'minimal patch'
                old.update(data[0])
                for f in data[1]:del old[f]
        assert state==target,'historical state'
        change.append(dict(count))
    assert receipt['historical']==gold,'historical answers'
    full=[[v,m] for (v,_),m in zip(PINS,maps)]
    sizes={k:[len(encode(v)),len(gzip.compress(encode(v),mtime=0))] for k,v in [('full',full),('delta',receipt['delta'])]}
    assert receipt['sizes']==sizes,'archive sizes'
    history_latest_errors=sum(sum(v!=a for v,a in zip(gold[-1][0],g[0]))+sum(v!=a for v,a in zip(gold[-1][1],g[1])) for g in gold)
    ratio=1-sum(costs['field'][:2])/sum(costs['full'][:2])
    gates={'current_exact':sum(errors['field'])==0,'history_exact':receipt['historical']==gold,'evaluations':ratio>=.5,'raw_archive':sizes['delta'][0]<sizes['full'][0]}
    return {'ids':len(ids),'release_sizes':[len(x) for x in maps],'questions_per_release':len(ids)*5+10,'errors':errors,'costs':costs,'valid':valid,'delta_changes':change,'archive_bytes':sizes,'latest_only_history_errors':history_latest_errors,'evaluation_reduction':ratio,'gates':gates}
def main(assets,out):
    start=time.perf_counter();source=load_sql(assets);p=out/'receipt.json';r=json.loads(p.read_bytes());s=verify(source,r)
    controls={}
    for label in ('wrong-answer','absent-field','missing-delta','wrong-version','stale-aggregate','cost'):
        b=copy.deepcopy(r)
        if label=='wrong-answer':b['answers']['field'][0][0][0]=[2,'bogus']
        elif label=='absent-field':
            answers=b['historical'][0][0];j=next(i for i,v in enumerate(answers) if v==[1]);answers[j]=[2,False]
        elif label=='missing-delta':b['delta'][0][1].pop()
        elif label=='wrong-version':b['delta'][1][0]='other'
        elif label=='stale-aggregate':b['answers']['field'][-1][1][0]=['bogus']
        elif label=='cost':b['costs']['field'][0][0]+=1
        try:verify(source,b)
        except AssertionError:controls[label]=True
        else:controls[label]=False
    assert all(controls.values())
    s.update(controls=controls,audit_s=time.perf_counter()-start,audit_peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=hashlib.sha256(p.read_bytes()).hexdigest())
    (out/'summary.json').write_text(json.dumps(s,indent=2)+'\n');print(json.dumps(s,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('assets',type=Path);a.add_argument('out',type=Path);p=a.parse_args();main(p.assets,p.out)
