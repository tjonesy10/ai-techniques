"""Transactional source-bound deltas with optional full-snapshot anchors."""
import json,os,pathlib,resource,sqlite3,sys,time
from tools.x218_prepare import blob,sha
from tools.x226_index import parse_index,read_block,cursor_blocks
def connect(p):
    c=sqlite3.connect(p,isolation_level=None);c.execute('PRAGMA journal_mode=WAL');c.execute('PRAGMA synchronous=FULL');return c
def setup(p,m):
    c=connect(p)
    c.executescript('''CREATE TABLE meta(cursor INTEGER, source TEXT, idx TEXT);
    CREATE TABLE pointer(idx INTEGER PRIMARY KEY, run TEXT, pos INTEGER, party TEXT, kind TEXT, row BLOB, UNIQUE(run,pos));
    CREATE TABLE contact(run TEXT, party TEXT, ns INTEGER, nr INTEGER, fs INTEGER, ls INTEGER, fr INTEGER, lr INTEGER, PRIMARY KEY(run,party));
    CREATE TABLE receipt(idx INTEGER PRIMARY KEY,payload BLOB);
    CREATE TABLE head(run TEXT PRIMARY KEY, seq INTEGER, digest TEXT);
    CREATE TABLE anchor(idx INTEGER PRIMARY KEY,payload BLOB);''')
    c.execute('INSERT INTO meta VALUES(?,?,?)',(0,m['fixture_hashes']['visible.json'],m['index_sha256']));c.close()
def die(cut,i,stage):
    if cut==(i,stage):os._exit(93)
def process_row(c,i,e):
    run,party,k=e['run'],e['party'],e['kind']
    c.execute('INSERT INTO pointer VALUES(?,?,?,?,?,?)',(i,run,e['position'],party,k,blob(e)))
    send=k=='send';v=(run,party,int(send),int(not send),e['position'] if send else None,e['position'] if send else None,e['position'] if not send else None,e['position'] if not send else None)
    c.execute('''INSERT INTO contact VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(run,party) DO UPDATE SET
      ns=ns+excluded.ns,nr=nr+excluded.nr,fs=coalesce(fs,excluded.fs),ls=coalesce(excluded.ls,ls),fr=coalesce(fr,excluded.fr),lr=coalesce(excluded.lr,lr)''',v)
def snapshot(c,run):
    out={}
    for party,ns,nr,fs,ls,fr,lr in c.execute('SELECT party,ns,nr,fs,ls,fr,lr FROM contact WHERE run=? ORDER BY party',(run,)):
        out[party]={'send_count':ns,'inbound_count':nr,'first_send':fs,'last_send':ls,'first_inbound':fr,'last_inbound':lr,'outbound_after_inbound':ls is not None and (lr is None or ls>lr),'pointers':[]}
    for party,row in c.execute('SELECT party,row FROM pointer WHERE run=? ORDER BY pos',(run,)):
        e=json.loads(row);out[party]['pointers'].append([e['position'],e['kind'],e['source_sha256']])
    return out
def changed_summary(c,e):
    ns,nr,fs,ls,fr,lr=c.execute('SELECT ns,nr,fs,ls,fr,lr FROM contact WHERE run=? AND party=?',(e['run'],e['party'])).fetchone()
    return {'send_count':ns,'inbound_count':nr,'first_send':fs,'last_send':ls,'first_inbound':fr,'last_inbound':lr,'outbound_after_inbound':ls is not None and (lr is None or ls>lr)}
def delta(c,i,e,period):
    run=e['run'];h=c.execute('SELECT seq,digest FROM head WHERE run=?',(run,)).fetchone()
    seq,previous=(h[0]+1,h[1]) if h is not None else (1,sha(blob(['origin',run])))
    point=[e['position'],e['kind'],e['source_sha256']]
    anchor=None
    if period and seq%period==0:
        anchor={'idx':i,'run':run,'seq':seq,'contacts':snapshot(c,run)}
        c.execute('INSERT INTO anchor VALUES(?,?)',(i,blob(anchor)))
    core={'idx':i,'run':run,'seq':seq,'position':e['position'],'party':e['party'],'pointer':point,'summary':changed_summary(c,e),'previous':previous,'anchor_sha256':sha(blob(anchor)) if anchor is not None else None}
    digest=sha(blob(core));r={**core,'digest':digest}
    c.execute('INSERT INTO head VALUES(?,?,?) ON CONFLICT(run) DO UPDATE SET seq=excluded.seq,digest=excluded.digest',(run,seq,digest))
    return r
def worker(idx,db,m,cut,trace,period):
    c=connect(db);cursor,source,ih=c.execute('SELECT * FROM meta').fetchone();assert source==m['fixture_hashes']['visible.json'] and ih==m['index_sha256']
    raw=(idx/'index.json').read_bytes();d=parse_index(raw,ih,source)
    fd=os.open(trace,os.O_WRONLY|os.O_CREAT|os.O_APPEND,0o600);os.write(fd,blob(['index',len(raw)])+b'\n')
    with (idx/'blocks.bin').open('rb') as f:
        for b in cursor_blocks(d,cursor):
            items,n=read_block(f,b);os.write(fd,blob(['block',n])+b'\n')
            for i,e in enumerate(items,b['first']):
                if i<cursor:continue
                c.execute('BEGIN IMMEDIATE');die(cut,i,0);process_row(c,i,e);die(cut,i,1)
                r=delta(c,i,e,period)
                c.execute('INSERT INTO receipt VALUES(?,?)',(i,blob(r)));c.execute('UPDATE meta SET cursor=?',(i+1,));c.commit();die(cut,i,2)
    c.close();os.close(fd)
def run(idx,manifest,out,mode,period):
    t=time.perf_counter();m=json.loads(manifest.read_text());count=m['projected_count'];out.mkdir(parents=True,exist_ok=False);db=out/'state.sqlite';setup(db,m)
    cuts=[(int((j+1)*count/25),j%3) for j in range(24)] if mode=='crash' else [];assert len(set(x[0] for x in cuts))==len(cuts)
    seen=[];trace=out/'reads.jsonl'
    for cut in [*cuts,None]:
        pid=os.fork()
        if pid==0:
            try:worker(idx,db,m,cut,trace,period)
            except BaseException:
                import traceback;traceback.print_exc();os._exit(95)
            os._exit(0)
        _,st=os.waitpid(pid,0);assert os.WIFEXITED(st);code=os.WEXITSTATUS(st);assert code==(93 if cut else 0)
        c=connect(db);cur=c.execute('SELECT cursor FROM meta').fetchone()[0];c.close()
        if cut:
            i,stage=cut;assert cur==i+int(stage==2);seen.append({'index':i,'stage':stage,'exit':code,'cursor':cur})
        else:assert cur==count
        assert time.perf_counter()-t<120
    c=connect(db)
    with (out/'receipts.jsonl').open('wb') as f:
        for (r,) in c.execute('SELECT payload FROM receipt ORDER BY idx'):f.write(r+b'\n')
    with (out/'anchors.jsonl').open('wb') as f:
        for (r,) in c.execute('SELECT payload FROM anchor ORDER BY idx'):f.write(r+b'\n')
    c.close()
    reads=[json.loads(l) for l in trace.read_bytes().splitlines()]
    (out/'cuts.json').write_text(json.dumps(seen)+'\n')
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-t,'peak_parent_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'peak_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'source_bytes':sum(x[1] for x in reads),'read_calls':len(reads),'closed_db_bytes':db.stat().st_size,'receipt_bytes':(out/'receipts.jsonl').stat().st_size,'anchor_bytes':(out/'anchors.jsonl').stat().st_size,'period':period,'worker_starts':len(cuts)+1},indent=2)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:4]),sys.argv[4],int(sys.argv[5]))
