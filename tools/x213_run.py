"""Local durable intent authorization with real process exits; never sends email."""
import argparse,hashlib,json,os,pathlib,resource,sqlite3,time
ROOT=pathlib.Path(__file__).resolve().parents[1]
CONDITIONS=('unchanged','unrelated','same_case','next_day','corrupt_proposal','revoked')
STRATEGIES=('blind','global','scoped')
CRASHES=('none','before','after')
def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def db(path):return sqlite3.connect(path,timeout=10)
def source_candidates(visible,receipts):
    pin=json.loads((ROOT/'runs/X213-dev-001/source-manifest.json').read_text())
    v=visible.read_bytes();r=receipts.read_bytes();assert sha(v)==pin['x212_visible_sha256'] and sha(r)==pin['x212_receipts_sha256']
    tapes=json.loads(v);pred=json.loads(r);due=[x for x in pred if x['policy']];assert len(due)==16
    out=[]
    for q in due:
        src=[e for e in tapes[q['seed']] if e['kind']=='observation' and e['day']<=q['day'] and e['case']==q['case']]
        assert src[-1]['id']==q['last_id']
        out.append((q['seed'],q['day'],q['case'],len(src),sha(blob(src))))
    return out
def schema(path):
    with db(path) as c:
        c.executescript("""PRAGMA journal_mode=WAL;
CREATE TABLE state(id TEXT PRIMARY KEY, global_rev INTEGER, case_rev INTEGER, day INTEGER, source_digest TEXT, due INTEGER);
CREATE TABLE proposal(id TEXT PRIMARY KEY, global_rev INTEGER, case_rev INTEGER, day INTEGER, source_digest TEXT, strategy TEXT);
CREATE TABLE receipt(id TEXT PRIMARY KEY, accepted INTEGER);
CREATE TABLE effect(id TEXT PRIMARY KEY);
CREATE TABLE trial(id TEXT PRIMARY KEY, seed TEXT, original_day INTEGER, case_id TEXT, scenario TEXT, strategy TEXT, crash TEXT);
CREATE TABLE attempt(id TEXT, ordinal INTEGER, exit_code INTEGER, receipts INTEGER, effects INTEGER, PRIMARY KEY(id,ordinal));
""")
def populate(path,candidates):
    ids=[]
    with db(path) as c:
        for seed,day,case,rev,digest in candidates:
            for condition in CONDITIONS:
                for strategy in STRATEGIES:
                    for crash in CRASHES:
                        id=f'{seed}/{day}/{case}/{condition}/{strategy}/{crash}';ids.append((id,crash))
                        c.execute("INSERT INTO trial VALUES(?,?,?,?,?,?,?)",(id,seed,day,case,condition,strategy,crash))
                        c.execute("INSERT INTO proposal VALUES(?,?,?,?,?,?)",(id,0,rev,day,'0'*64 if condition=='corrupt_proposal' else digest,strategy))
                        c.execute("INSERT INTO state VALUES(?,?,?,?,?,?)",(id,int(condition in ('unrelated','same_case')),rev+int(condition=='same_case'),day+int(condition=='next_day'),sha(blob([digest,'fresh'])) if condition=='same_case' else digest,int(condition not in ('same_case','next_day','revoked'))))
    return ids
def release(path,id,crash='none'):
    c=db(path);c.execute('BEGIN IMMEDIATE')
    old=c.execute('SELECT accepted FROM receipt WHERE id=?',(id,)).fetchone()
    if old is not None:
        c.commit();c.close();return old[0]
    g,v,d,s,due=c.execute('SELECT global_rev,case_rev,day,source_digest,due FROM state WHERE id=?',(id,)).fetchone()
    pg,pv,pd,ps,strategy=c.execute('SELECT global_rev,case_rev,day,source_digest,strategy FROM proposal WHERE id=?',(id,)).fetchone()
    common=bool(due and d==pd and s==ps)
    accepted=int(strategy=='blind' or (common and (g==pg if strategy=='global' else v==pv)))
    c.execute('INSERT INTO receipt VALUES(?,?)',(id,accepted))
    if accepted:c.execute('INSERT INTO effect VALUES(?)',(id,))
    if crash=='before':os._exit(71)
    c.commit()
    if crash=='after':os._exit(72)
    c.close();return accepted
def counts(path,id):
    with db(path) as c:
        return tuple(c.execute(f'SELECT count(*) FROM {t} WHERE id=?',(id,)).fetchone()[0] for t in ('receipt','effect'))
def main():
    p=argparse.ArgumentParser()
    for k in ('visible','receipts','output'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();start=time.perf_counter();a.output.mkdir(parents=True,exist_ok=True);path=a.output/'intents.sqlite';assert not path.exists()
    candidates=source_candidates(a.visible,a.receipts);schema(path);trials=populate(path,candidates);codes=[]
    for id,crash in trials:
        if crash=='none':release(path,id);code=0
        else:
            pid=os.fork()
            if pid==0:
                release(path,id,crash);os._exit(99)
            _,status=os.waitpid(pid,0);assert os.WIFEXITED(status);code=os.WEXITSTATUS(status);assert code=={'before':71,'after':72}[crash]
        observed=[(id,1,code,*counts(path,id))]
        for i in (2,3):
            release(path,id);observed.append((id,i,0,*counts(path,id)))
        with db(path) as c:c.executemany('INSERT INTO attempt VALUES(?,?,?,?,?)',observed)
        assert time.perf_counter()-start<120 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<1024**2
    with db(path) as c:
        outcome=c.execute("SELECT t.*,r.accepted,e.id IS NOT NULL FROM trial t JOIN receipt r USING(id) LEFT JOIN effect e USING(id) ORDER BY t.id").fetchall()
        attempts=c.execute('SELECT * FROM attempt ORDER BY id,ordinal').fetchall()
    body=blob(dict(outcomes=outcome,attempts=attempts));(a.output/'receipt.json').write_bytes(body)
    (a.output/'timing.json').write_text(json.dumps(dict(receipt_sha256=sha(body),trials=len(outcome),attempts=len(attempts),wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,db_bytes=path.stat().st_size),indent=2)+'\n')
if __name__=='__main__':main()
