"""Transactional dirty-case persistence. Candidate business policy unchanged."""
import dataclasses,hashlib,json,pathlib,resource,sqlite3,sys,time
from tools.x215_run import Case
from tools.x216_run import blob,sha,pack,unpack,process

def encode_case(key,c,compact):
    full=json.loads(pack({key:c},0,0,''))['cases'][key]
    if compact and c.closed:
        return blob({'type':'closed','family':c.family,'opened':c.opened,'last_input':c.last_input,'epoch':c.epoch,'state_digest':sha(blob(full))})
    return blob({'type':'full','state':full})

def decode_case(key,payload):
    d=json.loads(payload)
    if d['type']=='closed':
        if set(d)!={'type','family','opened','last_input','epoch','state_digest'} or len(d['state_digest'])!=64:raise ValueError('tombstone structure')
        c=Case(d['family'],d['opened'],d['last_input']);c.closed=True;c.epoch=d['epoch'];return c
    if d['type']!='full' or set(d)!={'type','state'}:raise ValueError('full structure')
    raw=blob({'schema':1,'seed':0,'day':0,'prefix':'','cases':{key:d['state']}})
    return unpack(raw,sha(raw),0,0,'')[key]

def root(index):return sha(blob(sorted(index.items())))
def size(key,payload,digest):return len(key.encode())+len(payload)+len(digest.encode())

def initialize(path):
    db=sqlite3.connect(path)
    db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=FULL');db.execute('PRAGMA wal_autocheckpoint=0')
    db.executescript('CREATE TABLE state(case_id TEXT PRIMARY KEY,payload BLOB NOT NULL,digest TEXT NOT NULL);CREATE TABLE meta(id INTEGER PRIMARY KEY CHECK(id=1),payload BLOB NOT NULL,digest TEXT NOT NULL);')
    db.commit();return db

def save(db,cases,dirty,index,seed,day,prefix,compact):
    pending=[]
    for key in sorted(dirty):
        payload=encode_case(key,cases[key],compact);dig=sha(payload)
        if dig!=index.get(key):pending.append((key,payload,dig));index[key]=dig
    metadata=blob({'seed':seed,'day':day,'prefix':prefix,'root':root(index),'count':len(index)})
    md=sha(metadata)
    with db:
        db.executemany('INSERT INTO state VALUES(?,?,?) ON CONFLICT(case_id) DO UPDATE SET payload=excluded.payload,digest=excluded.digest',pending)
        db.execute('INSERT INTO meta VALUES(1,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,digest=excluded.digest',(metadata,md))
    return metadata,md,len(pending),sum(size(k,p,d) for k,p,d in pending)+len(metadata)+len(md)

def restore(db,seed,day,prefix,expected_root,expected_digest):
    row=db.execute('SELECT payload,digest FROM meta WHERE id=1').fetchone()
    if row is None:raise ValueError('missing metadata')
    payload,dig=row
    if sha(payload)!=dig or dig!=expected_digest:raise ValueError('metadata digest')
    meta=json.loads(payload)
    if (meta['seed'],meta['day'],meta['prefix'],meta['root'])!=(seed,day,prefix,expected_root):raise ValueError('binding')
    cases={};index={};read=len(payload)+len(dig);closed=0;full=0
    for key,payload,digest in db.execute('SELECT case_id,payload,digest FROM state ORDER BY case_id'):
        if sha(payload)!=digest:raise ValueError('case digest')
        index[key]=digest;read+=size(key,payload,digest);cases[key]=decode_case(key,payload)
        if json.loads(payload)['type']=='closed':closed+=1
        else:full+=1
    if root(index)!=expected_root or len(index)!=meta['count']:raise ValueError('root/count')
    return cases,read,closed,full

def run(inp,out,mode,manifest_path):
    start=time.perf_counter();resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CPU,(120,120))
    m=json.loads(manifest_path.read_text());raw=inp.read_bytes()
    assert sha(raw)==m['input_sha256'];rows=json.loads(raw);out.mkdir(parents=True,exist_ok=False)
    compact=mode=='compact';seed=None;db=None;results=[];bindings={};counts={'source_rows':0,'source_bytes':0,'checkpoint_written_bytes':0,'checkpoint_read_bytes':0,'checkpoint_row_updates':0,'checkpoint_rows_read':0,'daily_checkpoints':0,'wal_bytes_observed':0,'peak_db_bytes':0,'schema_wal_bytes':0,'max_tombstones':0}
    for row in rows:
        if row['seed']!=seed:
            if db:db.close()
            seed=row['seed'];path=out/f'seed-{seed}.sqlite';db=initialize(path)
            wal=pathlib.Path(str(path)+'-wal')
            counts['schema_wal_bytes']+=wal.stat().st_size if wal.exists() else 0
            db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
            cases={};index={};dirty=set();prefix=hashlib.sha256()
        b=blob(row)+b'\n';prefix.update(b);counts['source_rows']+=1;counts['source_bytes']+=len(b)
        r=process(row,cases);results.append(r)
        if row['class']!='report_cutoff':
            if r['case'] is not None:dirty.add(r['case'])
            continue
        dirty.update(r['followups']);day=row['day'];bound=prefix.hexdigest()
        metadata,digest,n,written=save(db,cases,dirty,index,seed,day,bound,compact)
        counts['checkpoint_written_bytes']+=written;counts['checkpoint_row_updates']+=n;counts['daily_checkpoints']+=1
        actual_root=root(index)
        counts['wal_bytes_observed']+=wal.stat().st_size if wal.exists() else 0
        cases.clear();dirty.clear()
        with sqlite3.connect(path) as reader:cases,read,tombs,full=restore(reader,seed,day,bound,actual_root,digest)
        reader.close()
        counts['checkpoint_reads']=counts.get('checkpoint_reads',0)+1;counts['checkpoint_read_bytes']+=read;counts['checkpoint_rows_read']+=tombs+full
        counts['max_tombstones']=max(counts['max_tombstones'],tombs)
        db.execute('PRAGMA wal_checkpoint(TRUNCATE)')
        counts['peak_db_bytes']=max(counts['peak_db_bytes'],path.stat().st_size)
        bindings[str(seed)]={'seed':seed,'day':day,'prefix':bound,'root':actual_root,'digest':digest,'case_count':len(cases),'tombstones':tombs,'full':full,'db_bytes':path.stat().st_size}
    if db:db.close()
    receipt=json.dumps(results,sort_keys=True).encode()+b'\n'
    (out/'receipts.json').write_bytes(receipt);(out/'bindings.json').write_text(json.dumps(bindings,indent=2)+'\n')
    counts.update(wall_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_sha256=sha(receipt))
    (out/'timing.json').write_text(json.dumps(counts,indent=2)+'\n')
if __name__=='__main__':run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]),sys.argv[3],pathlib.Path(sys.argv[4]))
