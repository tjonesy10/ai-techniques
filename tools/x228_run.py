"""Mock external authority, isolated SQLite effect rows, actual process exits."""
import hashlib,hmac,json,os,pathlib,resource,sqlite3,sys,time
from tools.x218_prepare import blob,sha
KEY=hashlib.sha256(b'X228 fixture service signing key (not a production key)').digest()
VARIANTS=('normal','timeout_before','timeout_after','crash_after','corrupt_response','corrupt_both','permanent_reject','stale_before','stale_race')
POLICIES=('blind','preflight','complete')
def connect(p):
    c=sqlite3.connect(p,isolation_level=None,timeout=5);c.execute('PRAGMA journal_mode=WAL');c.execute('PRAGMA synchronous=FULL');return c
def init(p):
    c=connect(p);c.executescript('CREATE TABLE scenario(id TEXT PRIMARY KEY,variant TEXT NOT NULL,epoch INTEGER NOT NULL,preflight INTEGER NOT NULL,calls INTEGER DEFAULT 0,queries INTEGER DEFAULT 0);CREATE TABLE effect(scenario TEXT NOT NULL,key TEXT NOT NULL,receipt BLOB NOT NULL,tag TEXT NOT NULL,PRIMARY KEY(scenario,key));');c.close()
def sign(receipt):return hmac.digest(KEY,blob(receipt),'sha256').hex()
def corrupt(r):
    return {'receipt':{**r['receipt'],'payload_sha256':'0'*64},'tag':r['tag']}
def submit(path,sid,request,enforce):
    c=connect(path)
    try:
        c.execute('BEGIN IMMEDIATE')
        v,epoch,n=c.execute('SELECT variant,epoch,calls FROM scenario WHERE id=?',(sid,)).fetchone();n+=1;c.execute('UPDATE scenario SET calls=? WHERE id=?',(n,sid))
        if v=='permanent_reject' or (enforce and epoch!=request['expected_epoch']):c.commit();return {'status':'rejected'}
        if v=='timeout_before' and n==1:c.commit();return {'status':'timeout'}
        existing=c.execute('SELECT receipt,tag FROM effect WHERE scenario=? AND key=?',(sid,request['key'])).fetchone()
        if existing:
            rec=json.loads(existing[0])
            if rec['payload_sha256']!=request['payload_sha256']:c.commit();return {'status':'rejected'}
            bound={'receipt':rec,'tag':existing[1]}
        else:
            rec={'scenario':sid,'key':request['key'],'payload_sha256':request['payload_sha256'],'expected_epoch':request['expected_epoch'],'effect_epoch':epoch}
            bound={'receipt':rec,'tag':sign(rec)}
            c.execute('INSERT INTO effect VALUES(?,?,?,?)',(sid,request['key'],blob(rec),bound['tag']))
        c.commit()
        if v=='timeout_after' and n==1:return {'status':'timeout'}
        if v in ('corrupt_response','corrupt_both'):bound=corrupt(bound)
        return {'status':'ok',**bound}
    finally:c.close()
def query(path,sid,key):
    c=connect(path)
    try:
        c.execute('BEGIN IMMEDIATE');v=c.execute('SELECT variant FROM scenario WHERE id=?',(sid,)).fetchone()[0];c.execute('UPDATE scenario SET queries=queries+1 WHERE id=?',(sid,));r=c.execute('SELECT receipt,tag FROM effect WHERE scenario=? AND key=?',(sid,key)).fetchone();c.commit()
        if r is None:return None
        bound={'receipt':json.loads(r[0]),'tag':r[1]}
        return corrupt(bound) if v=='corrupt_both' else bound
    finally:c.close()
def verified(response,sid,req):
    if not response or 'receipt' not in response or 'tag' not in response:return False
    r=response['receipt'];return r=={'scenario':sid,'key':req['key'],'payload_sha256':req['payload_sha256'],'expected_epoch':req['expected_epoch'],'effect_epoch':req['expected_epoch']} and hmac.compare_digest(sign(r),response['tag'])
def request(origin,sid,attempt):
    p=origin['plan']['payload']
    return {'key':sha(blob([sid,attempt])),'payload_sha256':sha(blob(p)),'expected_epoch':p['intent']['epoch']}
def result(status,response=None):
    return {'status':status,'proof':{k:response[k] for k in ('receipt','tag')} if response and 'receipt' in response else None}
def client(path,sid,origin,policy,recover=False):
    req=request(origin,sid,1);enforce=policy=='complete';blind=policy=='blind'
    c=connect(path);pre=c.execute('SELECT preflight FROM scenario WHERE id=?',(sid,)).fetchone()[0];c.close()
    if not blind and pre!=req['expected_epoch']:return result('rejected')
    if recover:
        if blind:r=submit(path,sid,request(origin,sid,2),False);return result('completed',r) if r['status']=='ok' else result('rejected') if r['status']=='rejected' else result('hold')
        q=query(path,sid,req['key'])
        if q is not None:return result('completed',q) if verified(q,sid,req) else result('hold')
        r=submit(path,sid,req,enforce)
    else:r=submit(path,sid,req,enforce)
    if r['status']=='rejected':return result('rejected')
    if blind:
        if r['status']=='ok':return result('completed',r)
        r=submit(path,sid,request(origin,sid,2),False)
        return result('completed',r) if r['status']=='ok' else result('rejected') if r['status']=='rejected' else result('hold')
    if verified(r,sid,req):return result('completed',r)
    q=query(path,sid,req['key'])
    if q is not None:return result('completed',q) if verified(q,sid,req) else result('hold')
    r=submit(path,sid,req,enforce)
    if r['status']=='rejected':return result('rejected')
    if verified(r,sid,req):return result('completed',r)
    q=query(path,sid,req['key'])
    return result('completed',q) if verified(q,sid,req) else result('hold')
def run(prep,out,policy):
    assert policy in POLICIES;start=time.perf_counter();origins=json.loads((prep/'origins.json').read_bytes());out.mkdir(parents=True,exist_ok=False);db=out/'service.sqlite';init(db);results=[]
    for origin in origins:
        p=origin['plan']['payload'];ep=p['intent']['epoch']
        for v in VARIANTS:
            sid=sha(blob([origin['plan']['id'],v]));current=origin['next_epoch'] if v in ('stale_before','stale_race') else ep;pre=origin['next_epoch'] if v=='stale_before' else ep
            c=connect(db);c.execute('INSERT INTO scenario(id,variant,epoch,preflight) VALUES(?,?,?,?)',(sid,v,current,pre));c.close();exit_code=None
            if v=='crash_after':
                pid=os.fork()
                if pid==0:
                    r=submit(db,sid,request(origin,sid,1),policy=='complete')
                    os._exit(93 if r['status']=='ok' else 95)
                _,st=os.waitpid(pid,0);assert os.WIFEXITED(st) and os.WEXITSTATUS(st)==93;exit_code=93
                r=client(db,sid,origin,policy,True)
            else:r=client(db,sid,origin,policy)
            results.append({'id':sid,'origin':origin['plan']['id'],'variant':v,'exit_code':exit_code,**r})
            assert time.perf_counter()-start<120
    c=connect(db);effects=[{'scenario':sid,'key':key,'receipt':json.loads(r),'tag':tag} for sid,key,r,tag in c.execute('SELECT * FROM effect ORDER BY scenario,key')]
    counts=[list(r) for r in c.execute('SELECT id,variant,epoch,preflight,calls,queries FROM scenario ORDER BY id')];c.execute('PRAGMA wal_checkpoint(TRUNCATE)');c.close()
    (out/'client.json').write_bytes(blob(results)+b'\n');(out/'effects.json').write_bytes(blob(effects)+b'\n');(out/'calls.json').write_bytes(blob(counts)+b'\n')
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-start,'parent_peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'child_peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'closed_service_db_bytes':db.stat().st_size},indent=2)+'\n')
if __name__=='__main__':run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]),sys.argv[3])
