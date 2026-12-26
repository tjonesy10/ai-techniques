"""Actual process-loss tests; synthetic signed events, local SQLite only."""
import copy,hashlib,hmac,json,os,pathlib,resource,sqlite3,sys,time
from tools.x221_run import decide
from tools.x218_prepare import blob,sha
def db(path):
    c=sqlite3.connect(path,isolation_level=None,timeout=5);c.execute('PRAGMA journal_mode=WAL');c.execute('PRAGMA synchronous=FULL');return c
def init(path,anchor):
    with db(path) as c:
        c.executescript('CREATE TABLE state(root TEXT NOT NULL);CREATE TABLE log(nonce TEXT PRIMARY KEY, payload TEXT NOT NULL);CREATE TABLE receipt(nonce TEXT PRIMARY KEY, payload TEXT NOT NULL, ack TEXT NOT NULL);')
        c.execute('INSERT INTO state VALUES(?)',(anchor,))
def signed(item,keys,anchor,nonce,body=None):
    x=copy.deepcopy(item);x['envelope']['state_digest']=anchor;x['envelope']['nonce']=nonce
    if body is not None:x['row']['body']=body
    x['envelope']['body_sha256']=sha(x['row']['body'].encode())
    x['tag']=hmac.digest(keys[x['envelope']['issuer']],blob(x['envelope']),'sha256').hex();return x
def payload(x):return sha(blob([x['envelope'],x['tag'],x['row']['body']]))
def chain(anchor,x):return sha(blob([anchor,x['envelope']]))
def cut_at(want,at):
    if want==at:os._exit(93)
def accept(path,x,keys,mode,cut=None):
    c=db(path)
    try:
        c.execute('BEGIN IMMEDIATE')
        e=x['envelope'];n=e['nonce'];ph=payload(x)
        previous=c.execute('SELECT payload,ack FROM receipt WHERE nonce=?',(n,)).fetchone()
        if previous:
            c.rollback()
            return previous[1] if previous[0]==ph else 'reject'
        root=c.execute('SELECT root FROM state').fetchone()[0]
        u=copy.deepcopy(x);u['current']['state_digest']=root;u['current']['consumed']=[]
        if decide(u,keys)['full'] is None:c.rollback();return 'reject'
        # A split interrupted log cannot safely imply acknowledgement; detect unresolved.
        if c.execute('SELECT 1 FROM log WHERE nonce=?',(n,)).fetchone():c.rollback();return 'incomplete'
        cut_at(cut,0)
        c.execute('INSERT INTO log VALUES(?,?)',(n,ph))
        if mode=='split':c.commit()
        cut_at(cut,1)
        if mode=='split':c.execute('BEGIN IMMEDIATE')
        new=chain(root,x);c.execute('UPDATE state SET root=?',(new,))
        if mode=='split':c.commit()
        cut_at(cut,2)
        if mode=='split':c.execute('BEGIN IMMEDIATE')
        ack=blob({'nonce':n,'payload':ph,'root':new}).decode()
        c.execute('INSERT INTO receipt VALUES(?,?,?)',(n,ph,ack));c.commit()
        cut_at(cut,3)
        return ack
    finally:c.close()
def snapshot(path):
    c=db(path)
    try:return {'root':c.execute('SELECT root FROM state').fetchone()[0],'log':c.execute('SELECT nonce,payload FROM log ORDER BY nonce').fetchall(),'receipts':c.execute('SELECT nonce,payload,ack FROM receipt ORDER BY nonce').fetchall()}
    finally:c.close()
def main(prep,out):
    start=time.perf_counter();d=json.loads((prep/'visible.json').read_text());truth=json.loads((prep/'truth.json').read_text());keys={k:bytes.fromhex(v) for k,v in json.loads((prep/'fixture-keys.json').read_text()).items()}
    selected=sorted((x for x in d if truth[x['id']]['variant']=='valid'),key=lambda x:sha(blob(['X222',x['id']])))[:16];assert len(selected)==16
    out.mkdir(parents=True,exist_ok=False);records=[]
    for x in selected:
        anchor=x['current']['state_digest'];x1=signed(x,keys,anchor,sha(blob([x['id'],1])));nextroot=chain(anchor,x1);x2=signed(x,keys,nextroot,sha(blob([x['id'],2])))
        tamper=signed(x1,keys,anchor,x1['envelope']['nonce'],x1['row']['body']+' modified')
        stale=signed(x1,keys,anchor,sha(blob([x['id'],'stale'])))
        for mode in ('split','atomic'):
            for cut in range(4):
                path=out/(x['id']+'-'+mode+'-'+str(cut)+'.db');init(path,anchor)
                pid=os.fork()
                if pid==0:
                    try:accept(path,x1,keys,mode,cut)
                    except BaseException:os._exit(95)
                    os._exit(94)
                _,status=os.waitpid(pid,0);assert os.WIFEXITED(status) and os.WEXITSTATUS(status)==93
                crash=snapshot(path);first=accept(path,x1,keys,mode);again=accept(path,x1,keys,mode);bad=accept(path,tamper,keys,mode);old=accept(path,stale,keys,mode);second=accept(path,x2,keys,mode);last=snapshot(path)
                records.append({'id':x['id'],'mode':mode,'cut':cut,'exit':os.WEXITSTATUS(status),'after_crash':crash,'first':first,'again':again,'tampered_nonce':bad,'stale':old,'second':second,'final':last,'db_bytes':path.stat().st_size})
                assert time.perf_counter()-start<120
    (out/'receipts.json').write_bytes(blob(records)+b'\n')
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'child_peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'db_bytes_total':sum(r['db_bytes'] for r in records),'rows':len(records)},indent=2)+'\n')
if __name__=='__main__':main(*map(pathlib.Path,sys.argv[1:]))
