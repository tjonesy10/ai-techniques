"""Single-writer durable signed observation, reducer state and planned intent."""
import collections,json,os,pathlib,resource,sqlite3,sys,time
from tools.x218_prepare import blob,sha
from tools.x217_run import encode_case,decode_case
from tools.x224_run import accept,reducer
from tools.x216_run import process
def connect(path):
    c=sqlite3.connect(path,isolation_level=None,timeout=5)
    c.execute('PRAGMA journal_mode=WAL');c.execute('PRAGMA synchronous=FULL')
    return c
def initialize(path,digest):
    c=connect(path)
    c.executescript('''
    CREATE TABLE meta(id INTEGER PRIMARY KEY CHECK(id=1), source TEXT NOT NULL, cursor INTEGER NOT NULL);
    CREATE TABLE state(seed INTEGER NOT NULL, case_id TEXT NOT NULL, payload BLOB NOT NULL, digest TEXT NOT NULL, predecessor TEXT NOT NULL, PRIMARY KEY(seed,case_id));
    CREATE TABLE nonce(seed INTEGER NOT NULL, nonce TEXT NOT NULL, digest TEXT NOT NULL, PRIMARY KEY(seed,nonce));
    CREATE TABLE canonical(position INTEGER PRIMARY KEY, payload BLOB NOT NULL);
    CREATE TABLE acceptance(input_index INTEGER PRIMARY KEY, payload BLOB NOT NULL);
    CREATE TABLE outbox(intent_id TEXT PRIMARY KEY, payload BLOB NOT NULL);
    ''')
    c.execute('INSERT INTO meta VALUES(1,?,0)',(digest,));c.close()
def cache(c,seed):
    cases={};roots={};seen={}
    for k,p,d,root in c.execute('SELECT case_id,payload,digest,predecessor FROM state WHERE seed=?',(seed,)):
        assert sha(p)==d;cases[k]=decode_case(k,p);roots[(seed,k)]=root
    for n,d in c.execute('SELECT nonce,digest FROM nonce WHERE seed=?',(seed,)):seen[n]=d
    return cases,roots,seen
def die(target,i,stage):
    if target is not None and target==(i,stage):os._exit(93)
def persist(c,seed,k,cases,roots):
    p=encode_case(k,cases[k],False);d=sha(p)
    c.execute('INSERT INTO state VALUES(?,?,?,?,?) ON CONFLICT(seed,case_id) DO UPDATE SET payload=excluded.payload,digest=excluded.digest,predecessor=excluded.predecessor',(seed,k,p,d,roots[(seed,k)]))
def outbox_rows(item,r):
    out=[];seed=item['row']['seed'];pos=item['position'];src=sha(blob(item))
    if 'action' in r and r['action'] is not None:
        out.append({'position':pos,'seed':seed,'case':r['case'],'kind':'observation','intent':r['action'],'file':r['file'],'source_sha256':src})
    elif 'followups' in r:
        for k,a in sorted(r['followups'].items()):out.append({'position':pos,'seed':seed,'case':k,'kind':'followup','intent':a,'file':None,'source_sha256':src})
    return [(sha(blob([v['seed'],v['position'],v['case'],v['kind']])),blob(v)) for v in out]
def worker(prep,path,digest,target):
    raw=(prep/'visible.json').read_bytes();assert sha(raw)==digest
    items=json.loads(raw);keys={k:bytes.fromhex(v) for k,v in json.loads((prep/'fixture-keys.json').read_bytes()).items()}
    c=connect(path);meta=c.execute('SELECT source,cursor FROM meta WHERE id=1').fetchone();assert meta[0]==digest
    seed=None
    for i in range(meta[1],len(items)):
        item=items[i];row=item['row'];current=row['seed']
        if current!=seed:seed=current;cases,roots,seen=cache(c,seed)
        c.execute('BEGIN IMMEDIATE')
        r=None;rec=None;dirty=[];n=None
        if row['class']=='report_cutoff':
            r=process(row,cases);dirty=list(r['followups'])
        else:
            status=accept(item,keys,roots,cases,seen)
            rec={'id':item['id'],'position':item['position'],'status':status,'output_index':item['position'] if status=='valid' else None,'input_sha256':sha(blob(item))}
            if status=='valid':
                event=item['envelope']['event'];r=reducer(row,event,cases);dirty=[event['case']];n=item['envelope']['nonce']
        die(target,i,0)
        for k in dirty:persist(c,seed,k,cases,roots)
        if n is not None:c.execute('INSERT INTO nonce VALUES(?,?,?)',(seed,n,seen[n]))
        die(target,i,1)
        if rec is not None:c.execute('INSERT INTO acceptance VALUES(?,?)',(i,blob(rec)))
        if r is not None:
            c.execute('INSERT INTO canonical VALUES(?,?)',(item['position'],blob(r)))
            c.executemany('INSERT INTO outbox VALUES(?,?)',outbox_rows(item,r))
        die(target,i,2)
        c.execute('UPDATE meta SET cursor=? WHERE id=1',(i+1,));c.commit()
        die(target,i,3)
    c.close()
def choose(items,labels,reference):
    groups=collections.defaultdict(list)
    for i,it in enumerate(items):
        row=it['row'];y=reference[it['position']];k=None
        if row['class']=='report_cutoff':k='cutoff'
        else:
            v=labels[it['id']]['variant']
            if v=='duplicate':k='duplicate'
            elif v!='valid':k='invalid'
            elif y['event']['kind']=='closure_confirmed':k='closure'
            elif row['class']=='user' and y['action'] is None:k='user_silence'
            elif row['class']=='email' and y['action'] is not None:k='email_action'
        if k:groups[k].append((sha(blob(['X225',it['id']])),i))
    cuts=[]
    assert len(groups)==6
    for k,vals in sorted(groups.items()):
        assert len(vals)>=4
        for stage,(_,i) in enumerate(sorted(vals)[:4]):cuts.append({'input_index':i,'stage':stage,'stratum':k})
    return sorted(cuts,key=lambda x:x['input_index'])
def export(path,out):
    c=connect(path);c.execute('PRAGMA wal_checkpoint(TRUNCATE)')
    results=[json.loads(r[0]) for r in c.execute('SELECT payload FROM canonical ORDER BY position')]
    receipts=[json.loads(r[0]) for r in c.execute('SELECT payload FROM acceptance ORDER BY input_index')]
    states=[{'seed':s,'case':k,'payload':json.loads(p),'digest':d,'predecessor':root} for s,k,p,d,root in c.execute('SELECT * FROM state ORDER BY seed,case_id')]
    nonces=[list(r) for r in c.execute('SELECT * FROM nonce ORDER BY seed,nonce')]
    intents=[{'id':n,'payload':json.loads(p)} for n,p in c.execute('SELECT * FROM outbox ORDER BY intent_id')]
    (out/'receipts.json').write_bytes(json.dumps(results,sort_keys=True).encode()+b'\n')
    for name,obj in [('acceptance',receipts),('states',states),('nonces',nonces),('outbox',intents)]:(out/(name+'.json')).write_bytes(blob(obj)+b'\n')
    meta=list(c.execute('SELECT source,cursor FROM meta WHERE id=1').fetchone());c.close();return meta
def run(prep,ref,manifest,out,mode):
    start=time.perf_counter();m=json.loads(manifest.read_text());raw=(prep/'visible.json').read_bytes();assert sha(raw)==m['fixture_hashes']['visible.json']
    for n,d in m['fixture_hashes'].items():assert sha((prep/n).read_bytes())==d
    items=json.loads(raw);labels=json.loads((prep/'labels.json').read_bytes());truthraw=(ref/'expected.json').read_bytes();assert sha(truthraw)==m['reference_sha256']
    reference=json.loads(truthraw);cuts=choose(items,labels,reference) if mode=='crash' else []
    out.mkdir(parents=True,exist_ok=False);path=out/'state.sqlite';initialize(path,m['fixture_hashes']['visible.json']);events=[]
    # Drop harness copies before forking; candidate reloads independently on each start.
    count=len(items);del items,labels,reference,truthraw
    for cut in [*cuts,None]:
        target=(cut['input_index'],cut['stage']) if cut is not None else None
        pid=os.fork()
        if pid==0:
            try:worker(prep,path,m['fixture_hashes']['visible.json'],target)
            except BaseException:
                import traceback;traceback.print_exc();os._exit(95)
            os._exit(0)
        _,status=os.waitpid(pid,0);assert os.WIFEXITED(status)
        code=os.WEXITSTATUS(status);assert code==(93 if cut else 0)
        c=connect(path);cursor=c.execute('SELECT cursor FROM meta').fetchone()[0];c.close()
        if cut:
            expect=cut['input_index']+int(cut['stage']==3);assert cursor==expect
            events.append({**cut,'exit_code':code,'observed_cursor':cursor,'expected_cursor':expect})
        else:assert cursor==count
        assert time.perf_counter()-start<120
    final=export(path,out);(out/'crashes.json').write_bytes(blob(events)+b'\n')
    (out/'timing.json').write_text(json.dumps({'mode':mode,'wall_s':time.perf_counter()-start,'peak_parent_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'peak_child_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'worker_starts':len(cuts)+1,'worker_source_bytes':len(raw)*(len(cuts)+1),'harness_source_bytes':len(raw),'closed_db_bytes':path.stat().st_size,'final_cursor':final[1],'source_sha256':final[0]},indent=2)+'\n')
if __name__=='__main__':run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]),pathlib.Path(sys.argv[3]),pathlib.Path(sys.argv[4]),sys.argv[5])
