"""Independent SQLite relational semantics, not the recurrence implementation."""
import copy
import gzip
import hashlib
import json
import sqlite3
import sys
import time
import collections
from pathlib import Path
from tools.x466_wsp_factored import fixture

def sql_trace(n,schema,rules,facts):
    db=sqlite3.connect(':memory:')
    fields={}
    for p,a in sorted(schema.items()):
        cols=[f'c{i}' for i in range(a)]
        fields[p]=cols
        db.execute(f"CREATE TABLE {p} ({','.join(c+' INTEGER NOT NULL' for c in cols)}, PRIMARY KEY ({','.join(cols)}))")
    for p,ts in facts:
        db.execute(f"INSERT INTO {p} VALUES ({','.join('?' for _ in ts)})",ts)
    def snapshot():
        blob=bytearray()
        for p,cols in fields.items():
            offset=len(blob);blob.extend(bytes(n**len(cols)))
            for vals in db.execute(f"SELECT * FROM {p}"):
                i=0
                for v in vals:i=i*n+v
                blob[offset+i]=1
        return bytes(blob)
    sql=[]
    for r in rules:
        sources=[];conditions=[];bindings={}
        for j,a in enumerate(r.body):
            name=f't{j}';sources.append(f'{a.predicate} {name}')
            for k,t in enumerate(a.terms):
                col=f'{name}.c{k}'
                if type(t) is int:conditions.append(f'{col}={t}')
                elif t in bindings:conditions.append(f'{col}={bindings[t]}')
                else:bindings[t]=col
        head=','.join(str(t) if type(t) is int else bindings[t] for t in r.head.terms)
        sql.append((r.head.predicate,f"SELECT DISTINCT {head} FROM {','.join(sources)}"+(' WHERE '+' AND '.join(conditions) if conditions else '')))
    trace=[snapshot()]
    while True:
        changes=[(p,db.execute(q).fetchall()) for p,q in sql]
        for p,rows in changes:
            db.executemany(f"INSERT OR IGNORE INTO {p} VALUES ({','.join('?' for _ in fields[p])})",rows)
        trace.append(snapshot())
        if trace[-1]==trace[-2]:break
    db.close()
    return trace

def digest(tr):return [hashlib.sha256(s).hexdigest() for s in tr]
def require(condition):
    if not condition:raise ValueError("trace mismatch")
def check(row):
    n=row['n'];s,r,f=fixture(n,row['density'],row['seed'])
    tr=sql_trace(n,s,r,f);require(digest(tr)==row['trace'])
    for name,ff,rr in [('dropfact',f-{min(f)},r),('droprule',f,r[:1]+r[2:])]:
        mt=sql_trace(n,s,rr,ff);c=row['interventions'][name]
        require(c['trace']==digest(mt) and c['changed']==sum(a!=b for a,b in zip(tr[-1],mt[-1])))
def main(path):
    st=time.process_time();raw=gzip.decompress((path/'receipts.json.gz').read_bytes());rows=json.loads(raw)
    expected={(n,d,4662026+n*1000+int(d*100)*10+i) for n in (4,8,16,32) for d in (.08,.45) for i in range(4)}
    require(len(rows)==32 and {(r['n'],r['density'],r['seed']) for r in rows}==expected)
    times=collections.Counter()
    for r in rows:
        t=time.process_time();check(r);times[str(r['n'])]+=time.process_time()-t
    bad=copy.deepcopy(rows[0]);bad['trace'][-1]='0'*64
    bad2=copy.deepcopy(rows[0]);bad2['interventions']['dropfact']['changed']+=1
    reject=0
    for b in [bad,bad2]:
        try:check(b)
        except ValueError:reject+=1
    require(reject==2)
    (path/'audit.json').write_text(json.dumps(dict(cases=len(rows),interventions=2*len(rows),corruptions_rejected=reject,sha256=hashlib.sha256(raw).hexdigest(),cpu_s=time.process_time()-st,by_domain_cpu=times),indent=2,sort_keys=True)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
