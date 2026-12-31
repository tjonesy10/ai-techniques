"""Local source-bound patch checkpointing; atomically publish completed work."""
import copy,json,os,sqlite3
from runtime import recurrent_pointer as rp

def connect(path):
    db=sqlite3.connect(path,isolation_level=None,timeout=5)
    db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=FULL')
    return db
def setup(db):
    db.executescript('''
CREATE TABLE authority(scope TEXT PRIMARY KEY,source TEXT,epoch INTEGER,doc TEXT);
CREATE TABLE jobs(scope TEXT, request TEXT, body TEXT, PRIMARY KEY(scope,request));
CREATE TABLE receipts(scope TEXT, request TEXT, body TEXT, PRIMARY KEY(scope,request));
''')
def initialize(db,scope,source,doc):
    db.execute('INSERT INTO authority VALUES(?,?,0,?)',(scope,source,rp.canonical(doc)))
def current(db,scope):
    r=db.execute('SELECT source,epoch,doc FROM authority WHERE scope=?',(scope,)).fetchone()
    if r is None:return None
    return dict(source=r[0],epoch=r[1],doc=json.loads(r[2]))
def binding(scope,source,epoch,initial,patch,request):
    return dict(scope=scope,source=source,epoch=epoch,doc=rp.digest(initial),plan=rp.digest([initial,patch]),request=request,program='pointer-v1')
def get_job(db,scope,request):
    r=db.execute('SELECT body FROM jobs WHERE scope=? AND request=?',(scope,request)).fetchone()
    return json.loads(r[0]) if r else None
def get_receipt(db,scope,request):
    r=db.execute('SELECT body FROM receipts WHERE scope=? AND request=?',(scope,request)).fetchone()
    return json.loads(r[0]) if r else None
def authority_matches(db,b):
    a=current(db,b['scope'])
    return a is not None and a['source']==b['source'] and a['epoch']==b['epoch'] and rp.digest(a['doc'])==b['doc']
def supported_plan(patch):
    return type(patch)==list and bool(patch) and all(
        type(op)==dict and op.get('op') in ('test','replace','remove')
        and type(op.get('path'))==str
        and ('value' in op if op['op']!='remove' else bool(op['path']))
        for op in patch
    )
def start(db,b,doc,patch):
    if not supported_plan(patch):return 'hold'
    db.execute('BEGIN IMMEDIATE')
    try:
        if b!=binding(b['scope'],b['source'],b['epoch'],doc,patch,b['request']):
            db.rollback();return 'hold'
        j=get_job(db,b['scope'],b['request'])
        if j is not None:
            db.rollback();return 'existing' if j['binding']==b and j['initial']==doc and j['patch']==patch else 'hold'
        if not authority_matches(db,b):
            db.rollback();return 'hold'
        j=dict(binding=b,initial=doc,patch=patch,cursor=0,staged=doc,events=[],status='working')
        db.execute('INSERT INTO jobs VALUES(?,?,?)',(b['scope'],b['request'],rp.canonical(j)));db.commit();return 'first'
    except BaseException:db.rollback();raise
def claim(j):
    p=dict(binding=j['binding'],cursor=j['cursor'],staged=rp.digest(j['staged']))
    return dict(body=p,sha=rp.digest(p))
def valid_claim(j,c):return j is not None and c==claim(j)
def stage(db,scope,request,c,decoder,crash=None):
    db.execute('BEGIN IMMEDIATE')
    try:
        j=get_job(db,scope,request)
        if not valid_claim(j,c) or j['status']!='working' or not authority_matches(db,j['binding']):
            db.rollback();return 'hold'
        # Never mutate the external authority; independently check typed observation.
        i=j['cursor'];op=j['patch'][i];doc=copy.deepcopy(j['staged']);before=rp.digest(doc);tokens=None;obs=None;ok=False
        try:
            tokens=decoder(op['path']);p,k,v=rp.resolve(doc,tokens)
            o=rp.observation(doc,i,op['path'],tokens,v)
            if not rp.check_observation(o,doc,i,op['path']):raise AssertionError('bad typed observation')
            obs=o['sha']
            if op['op']=='test':
                if not rp.equal(v,op['value']):raise rp.Bad('test')
            elif op['op']=='replace':
                if p is None:doc=copy.deepcopy(op['value'])
                else:p[k]=copy.deepcopy(op['value'])
            elif op['op']=='remove':
                if p is None:raise rp.Bad('root remove')
                del p[k]
            else:raise rp.Bad('unsupported')
            ok=True
        except rp.Bad:pass
        j['events'].append(dict(index=i,before=before,tokens=None if tokens is None else rp.digest(tokens),obs=obs,after=rp.digest(doc) if ok else None))
        if ok:
            j['staged']=doc;j['cursor']+=1
            if j['cursor']==len(j['patch']):j['status']='ready'
        else:j['status']='failed'
        db.execute('UPDATE jobs SET body=? WHERE scope=? AND request=?',(rp.canonical(j),scope,request))
        if crash=='before':os._exit(71)
        db.commit()
        if crash=='after':os._exit(72)
        return j['status']
    except BaseException:db.rollback();raise
def settle(db,scope,request,c,crash=None):
    db.execute('BEGIN IMMEDIATE')
    try:
        j=get_job(db,scope,request)
        if not valid_claim(j,c):db.rollback();return 'hold',None
        previous=get_receipt(db,scope,request)
        if previous is not None:
            db.rollback();return 'historical',previous
        if j['status']!='ready' or not authority_matches(db,j['binding']):
            db.rollback();return 'hold',None
        reference=rp.run(j['initial'],j['patch'],rp.decode_direct)
        if not reference['ok'] or reference['result']!=rp.digest(j['staged']) or reference['events']!=j['events']:
            db.rollback();return 'hold',None
        body=dict(binding=j['binding'],claim=c['sha'],events=rp.digest(j['events']),result=reference['result'],new_epoch=j['binding']['epoch']+1)
        receipt=dict(body=body,sha=rp.digest(body))
        db.execute('UPDATE authority SET epoch=?,doc=? WHERE scope=?',(body['new_epoch'],rp.canonical(j['staged']),scope))
        db.execute('INSERT INTO receipts VALUES(?,?,?)',(scope,request,rp.canonical(receipt)))
        if crash=='before':os._exit(73)
        db.commit()
        if crash=='after':os._exit(74)
        return 'first',receipt
    except BaseException:db.rollback();raise
def advance_same(db,scope,source):
    db.execute('BEGIN IMMEDIATE')
    db.execute('UPDATE authority SET source=?,epoch=epoch+1 WHERE scope=?',(source,scope));db.commit()
