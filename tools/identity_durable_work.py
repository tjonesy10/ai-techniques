"""X122 candidate: offline synthetic annotations of pinned public XML definitions."""
import argparse, hashlib, json, os, resource, sqlite3, subprocess, sys, tempfile, time
from pathlib import Path
from namespace_authority import FILES, fixture, parse, canonical, digest

SCENARIOS=('clean','stale-recoverable','unavailable')
ARMS=('raw','scoped-blind','durable')
# event-id, expected annotation revision, goal revision, claimed digest validity, text
EVENTS=(('a',0,1,True,'A'),('stale',0,1,True,'B'),('b',1,1,True,'B'),('b',1,1,True,'B'),
        ('b',1,1,True,'C'),None,('oldgoal',2,1,True,'C'),('oldsource',2,2,False,'D'),
        ('revert',2,2,True,'A'),('revert',2,2,True,'A'))

def open_db(path=':memory:'):
    db=sqlite3.connect(path,isolation_level=None)
    db.execute('PRAGMA synchronous=FULL')
    db.executescript('''CREATE TABLE IF NOT EXISTS state (target TEXT, revision INT, value TEXT, goal INT);
    CREATE TABLE IF NOT EXISTS effects (event TEXT, target TEXT, revision INT, value TEXT, goal INT);
    CREATE TABLE IF NOT EXISTS receipts (event TEXT PRIMARY KEY, payload TEXT);
    INSERT INTO state SELECT NULL,0,NULL,1 WHERE NOT EXISTS(SELECT 1 FROM state);''')
    return db

def state(db):
    return list(db.execute('SELECT * FROM state').fetchone())
def snapshot(db):
    return [state(db),[list(x) for x in db.execute('SELECT * FROM effects ORDER BY rowid')],
            [list(x) for x in db.execute('SELECT * FROM receipts ORDER BY event')]]
def reset(db):
    db.executescript('DELETE FROM state; DELETE FROM effects; DELETE FROM receipts; INSERT INTO state VALUES(NULL,0,NULL,1);')
def apply(db,event,identity,held,arm,claimed_hash,actual_hash,crash=None,split=False):
    db.execute('BEGIN IMMEDIATE')
    if event is None:
        db.execute('UPDATE state SET goal=2');db.commit();return 'goal'
    eid,expected,goal,_,val=event
    payload=json.dumps([identity,expected,goal,claimed_hash,val],separators=(',',':'))
    prior=db.execute('SELECT payload FROM receipts WHERE event=?',(eid,)).fetchone()
    old_target,rev,old_value,current_goal=state(db)
    status='apply'
    if held:status='hold'
    elif arm=='durable' and claimed_hash!=actual_hash:status='source-stale'
    elif identity is None:status='no-match'
    elif arm=='durable' and prior:status='replay' if prior[0]==payload else 'conflict'
    elif arm=='durable' and goal!=current_goal:status='goal-stale'
    elif arm=='durable' and expected!=rev and not split:status='revision-stale'
    if status!='apply':
        db.commit();return status
    rev+=1
    db.execute('UPDATE state SET target=?,revision=?,value=?',(identity,rev,val))
    db.execute('INSERT INTO effects VALUES(?,?,?,?,?)',(eid,identity,rev,val,current_goal))
    if arm=='durable' and not split:db.execute('INSERT INTO receipts VALUES(?,?)',(eid,payload))
    if crash=='before':os._exit(71)
    db.commit()
    if crash=='after':os._exit(72)
    if arm=='durable' and split:
        db.execute('BEGIN IMMEDIATE');db.execute('INSERT INTO receipts VALUES(?,?)',(eid,payload));db.commit()
    return status

def resolve_cases(assets):
    data,p,target,bykey,all_cases=fixture(assets)
    cases=[c for c in all_cases if c['kind']!='declaration']
    receipts=[]; costs=[]
    for sc in SCENARIOS:
        for arm in ARMS:
            db=open_db(); maps={};attempted=set();requests=lookups=read_bytes=0
            if sc=='clean':maps={s:(FILES[s][1],p[s]['uris']) for s in FILES if s!='DI'}
            elif sc=='stale-recoverable':maps={s:(FILES['DI'][1],p['DI']['uris']) for s in FILES if s!='DI'}
            for i,c in enumerate(cases):
                src=c['source'];actual=FILES[src][1];raw=c['raw'];held=False
                if arm=='raw':identity=raw if raw in target else None
                else:
                    table=maps.get(src)
                    if table is None or table[0]!=actual:
                        if src not in attempted:
                            attempted.add(src);lookups+=1
                            b=None if sc=='unavailable' else data[src]
                            if b is not None:
                                read_bytes+=len(b)
                                if digest(b)==actual:maps[src]=(actual,parse(b)['uris'])
                            if src not in maps or maps[src][0]!=actual:requests+=1
                        table=maps.get(src)
                    held=table is None or table[0]!=actual
                    identity=None if held else bykey.get(canonical(raw,table[1]))
                reset(db)
                for step,event in enumerate(EVENTS):
                    h=actual if event is None or event[3] else FILES['DI'][1]
                    status=apply(db,event,identity,held,arm,h,actual)
                    count=db.execute('SELECT COUNT(*) FROM effects').fetchone()[0]
                    receipts.append([sc,arm,i,step,status,*state(db),count])
            db.close();costs.append([sc,arm,lookups,read_bytes,requests])
    return cases,receipts,costs

def child(path,target,hash_,when,split):
    db=open_db(path);apply(db,EVENTS[0],target,False,'durable',hash_,hash_,crash=when,split=split)

def faults(assets,cases):
    # Independently derive correct scoped binding for each chosen reference.
    _,p,_,bykey,_=fixture(assets)
    selected=[]
    for src in ('Machinery','Robotics'):
        for i,c in enumerate(cases):
            if c['source']==src and c['kind']=='reference' and bykey.get(canonical(c['raw'],p[src]['uris'])):
                selected.append((i,c)); 
                if sum(x[1]['source']==src for x in selected)==3:break
    results=[]
    with tempfile.TemporaryDirectory() as td:
        for i,c in selected:
            h=FILES[c['source']][1];t=bykey[canonical(c['raw'],p[c['source']]['uris'])]
            for when in ('before','after'):
                for arm in ('atomic','split'):
                    path=Path(td)/f'{i}-{when}-{arm}.db'
                    db=open_db(path);db.close()
                    cmd=[sys.executable,__file__,'--child',str(path),t,h,when,arm]
                    completed=subprocess.run(cmd,capture_output=True,timeout=10)
                    db=open_db(path);before=snapshot(db)
                    status=apply(db,EVENTS[0],t,False,'durable',h,h,split=arm=='split')
                    after=snapshot(db);db.close()
                    results.append([i,when,arm,completed.returncode,before,status,after])
    return results

def run(assets,out):
    start=time.perf_counter()
    cases,receipts,costs=resolve_cases(assets)
    fault=faults(assets,cases)
    out.mkdir(parents=True,exist_ok=True)
    payload={'cases':cases,'decisions':receipts,'costs':costs,'crashes':fault}
    raw=json.dumps(payload,separators=(',',':'))+'\n'
    (out/'receipt.json').write_text(raw)
    (out/'timing.json').write_text(json.dumps({'elapsed_s':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'receipt_bytes':len(raw.encode())},indent=2)+'\n')
    print('cases',len(cases),'steps',len(receipts),'crashes',len(fault),flush=True)

if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='--child':
        _,_,path,target,h,when,arm=sys.argv;child(path,target,h,when,arm=='split')
    else:
        a=argparse.ArgumentParser();a.add_argument('assets',type=Path);a.add_argument('out',type=Path);p=a.parse_args();run(p.assets,p.out)
