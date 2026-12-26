"""Checkpoint/replay wrappers around frozen X215 Case policy and text parser."""
import dataclasses,hashlib,json,os,pathlib,resource,sys,time
from tools.x215_run import Case,Evidence
from tools.x214_run import parse

def blob(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha(b):return hashlib.sha256(b).hexdigest()

def pack(cases,seed,day,prefix):
    states={}
    for key,c in sorted(cases.items()):
        d=dataclasses.asdict(c)
        d['findings']=sorted(d['findings']);d['files']=sorted(d['files'])
        for v in d['evidence'].values():v['invalidated']=sorted(v['invalidated'])
        states[key]=d
    return blob({'schema':1,'seed':seed,'day':day,'prefix':prefix,'cases':states})

def unpack(raw,digest,seed,day,prefix):
    if sha(raw)!=digest:raise ValueError('checkpoint hash mismatch')
    d=json.loads(raw)
    if set(d)!= {'schema','seed','day','prefix','cases'} or (d['schema'],d['seed'],d['day'],d['prefix'])!=(1,seed,day,prefix):
        raise ValueError('checkpoint binding mismatch')
    cases={}
    for key,r in d['cases'].items():
        # Case's constructor initializes ordered evidence; restore values into this
        # order, never the lexical order chosen by JSON serialization.
        c=Case(r['family'],r['opened'],r['last_input'])
        if set(r)!=set(dataclasses.asdict(c)):raise ValueError('case schema')
        for k in ('epoch','review','settled','paused','closed','chased'):setattr(c,k,r[k])
        if set(r['evidence'])!=set(c.evidence) or set(r['verified'])!=set(c.verified):raise ValueError('family schema')
        c.evidence={s:Evidence(r['evidence'][s]['required'],r['evidence'][s]['received'],r['evidence'][s]['approved'],set(r['evidence'][s]['invalidated'])) for s in c.evidence}
        c.verified={s:r['verified'][s] for s in c.verified}
        c.findings=set(r['findings']);c.files=set(r['files'])
        cases[key]=c
    assert pack(cases,seed,day,prefix)==raw
    return cases

def process(row,cases):
    day=row['day']
    if row['class']=='report_cutoff':
        followups={};reports={}
        for key,c in sorted(cases.items()):
            if c.closed:continue
            a=c.follow_up(day)
            if a:followups[key]=a
            reports[key]=c.report(day)
        return {'followups':followups,'reports':reports}
    e=parse(row,{k:c.family for k,c in cases.items()})
    if e is None:return {'case':None,'event':None,'action':None,'file':None,'error':'parse abstention'}
    key=e['case']
    if e['kind']=='workstream_opened':cases[key]=Case(e['family'],day,day)
    cases[key].files.update(row['files'])
    try:a=cases[key].observe(e,day);err=None
    except (ValueError,KeyError,TypeError) as x:a=None;err=type(x).__name__+':'+str(x)
    fn=f'{key}_{a["subject"]}_v{a["revision"]}.pdf' if a and a['operation']=='submit_review' and a['subject'] else None
    if fn and fn not in cases[key].files:err='missing source attachment';fn=None
    return {'case':key,'event':e,'action':a,'file':fn,'error':err}

def atomic(path,raw):
    temp=path.with_suffix('.tmp')
    with temp.open('wb') as f:f.write(raw);f.flush();os.fsync(f.fileno())
    os.replace(temp,path)
    fd=os.open(path.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)

def run(inp,out,policy):
    t=time.perf_counter();resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3));resource.setrlimit(resource.RLIMIT_CPU,(120,120))
    rows=json.loads(inp.read_text());out.mkdir(parents=True,exist_ok=False);result=[];counts={'source_rows':0,'source_bytes':0,'checkpoint_written_bytes':0,'checkpoint_read_bytes':0,'daily_checkpoints':0,'peak_checkpoint_bytes':0}
    def do(row,cases):
        counts['source_rows']+=1;counts['source_bytes']+=len(blob(row))+1
        return process(row,cases)
    current=None;cases={};prefix=hashlib.sha256();history=[];last=0;sample=None
    for row in rows:
        if row['seed']!=current:current=row['seed'];cases={};prefix=hashlib.sha256();history=[];last=0
        if policy=='replay':
            history.append(row)
            if row['class']=='report_cutoff':
                cases={};daily=[]
                for i,old in enumerate(history):
                    r=do(old,cases)
                    if i>=last:daily.append(r)
                result.extend(daily);last=len(history)
            continue
        prefix.update(blob(row)+b'\n');result.append(do(row,cases))
        if row['class']=='report_cutoff':
            day=row['day'];bound=prefix.hexdigest();raw=pack(cases,current,day,bound);digest=sha(raw)
            path=out/'checkpoint.json';atomic(path,raw)
            counts['checkpoint_written_bytes']+=len(raw);counts['peak_checkpoint_bytes']=max(counts['peak_checkpoint_bytes'],len(raw))
            counts['daily_checkpoints']+=1
            cases.clear();retrieved=path.read_bytes();counts['checkpoint_read_bytes']+=len(retrieved)
            cases=unpack(retrieved,digest,current,day,bound)
            if sample is None:sample={'seed':current,'day':day,'prefix':bound,'digest':digest,'raw':retrieved.decode()}
    raw=json.dumps(result,sort_keys=True).encode();(out/'receipts.json').write_bytes(raw+b'\n')
    if policy=='checkpoint':(out/'sample.json').write_bytes(blob(sample)+b'\n')
    counts.update({'wall_s':time.perf_counter()-t,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'receipt_sha256':sha(raw+b'\n')})
    (out/'timing.json').write_text(json.dumps(counts,indent=2)+'\n')
if __name__=='__main__':run(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]),sys.argv[3])
