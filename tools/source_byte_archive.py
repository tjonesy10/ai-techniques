"""X131 actual bytes, source-free replay, storage and local transactional crash diagnostics."""
import argparse,json,resource,sqlite3,subprocess,sys,time
from pathlib import Path
from contextlib import closing
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from runtime import evidence_archive as arc,async_review as auth,evidence_board as board
from evidence_review_board import PREP,SCORES,MODEL,load,fixtures,calibrate,scope,gid,sha,bin_
from async_review_experiment import chosen
def run(prep,scores,out):
    out.mkdir(parents=True,exist_ok=False);start=time.perf_counter();cpu=time.process_time()
    p=load(prep,PREP);s=load(scores,SCORES);bank=fixtures(p,s);pri=calibrate(s['fp32']['rows']['cal'])
    raw={(gid(g),r['expected_hash']):r for g in p['groups']['test'] if g[0]['availability']=='verified' for r in g}
    path=out/'archive.db';arc.initialize(path);idx=0;late=[];plans={};stage_states={};first=None
    def emit(e,c=None,ev=None,prov=None,id_=None):
        nonlocal idx
        if id_ is None:id_=f'e{idx:06d}';idx+=1
        return id_,arc.dispatch(path,id_,e,c,ev,prov)
    for stage in (1,2):
        for r in bank[stage]:
            src=raw[r['case'],r['expected']];c=src['claim'].encode();e=src['evidence'].encode()
            pr=str(src['unique_id'])+':'+str(src['wiki_revision_id']);obs=None if r['status'] in (0,2) else e+b'!' if r['status'] in (1,3) else e
            assert (arc.sha(obs) if obs is not None else None)==r['observed']
            event=dict(op='observe',**scope(r));eid,_=emit(event,c,obs,pr)
            if first is None:first=(eid,event,c,obs,pr)
            if r['status'] in (0,1):emit(event,c,e,pr)
            if r['verified']:emit(dict(op='propose',**scope(r),model=MODEL,receipt=SCORES,verdict=r['pred'],confidence=r['confidence']))
            else:
                request=dict(op='request',**scope(r));i,_=emit(request);emit(request,id_=i)
        if stage==2:
            for e in late:
                i,_=emit(e);emit(e,id_=i)
        cap,q,ordered=chosen(bank[stage],stage,pri,1);emit(dict(op='configure',stage=stage,cap=cap,required=1));plans[str(stage)]=[r['case'] for r,g in q]
        for r,g in q:
            ticket=sha(f"{r['case']}:{stage}:A");a=dict(op='assign',**scope(r),ticket=ticket,group='A')
            i,_=emit(a);emit(a,id_=i);emit(a)
            e=a|{'op':'result','verdict':r['true']}
            if stage==1 and int(r['case'],16)%4==0:late.append(e)
            else:
                i,_=emit(e);emit(e,id_=i)
        for r in (next(r for r in bank[stage] if not r['verified']),ordered[cap]):
            emit(dict(op='publish',**scope(r)))
        eid,event,c,obs,pr=first;emit(event,c,obs,pr+'-different',id_=eid)
        stage_states[str(stage)]=board.projection(path)
    arc.replay(path,out/'restored.db')
    storage=storage_comparison(path,out)
    crashes=crash_trials(out);controls=corruption_trials(out)
    rec={'plans':plans,'stage_states':stage_states,'tables':auth.snapshot(path),'archive':arc.archive_manifest(path),'storage_logical':storage['logical'],'crashes':crashes,'controls':controls}
    (out/'receipt.json').write_text(board.canonical(rec)+'\n')
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-start,'parent_cpu_s':time.process_time()-cpu,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'archive_db_bytes':path.stat().st_size,'restored_db_bytes':(out/'restored.db').stat().st_size,'physical':storage['physical']})+'\n')
def storage_comparison(path,out):
    inline=out/'inline.db';cas=out/'archive-only.db'
    logical={'raw_inline':0,'raw_distinct':0,'envelope_inline':0,'envelope_distinct':0}
    raw_ids=set();envelope_ids=set()
    with closing(board.connect(path)) as src,closing(sqlite3.connect(inline)) as a,closing(sqlite3.connect(cas)) as b:
        a.execute('PRAGMA synchronous=FULL');b.execute('PRAGMA synchronous=FULL')
        a.execute('CREATE TABLE journal(seq INT PRIMARY KEY,event_id TEXT,outcome TEXT,replay INT,envelope BLOB,claim BLOB,evidence BLOB)')
        b.executescript(arc.SCHEMA)
        for seq,eid,dig,outcome,replayed in src.execute('SELECT * FROM journal ORDER BY seq'):
            env=arc.get(src,dig);z=json.loads(env);c=z['claim_blob'];e=z['evidence_blob']
            cb=arc.get(src,c) if c else None;eb=arc.get(src,e) if e else None
            logical['envelope_inline']+=len(env);envelope_ids.add(dig)
            for x,blob in ((c,cb),(e,eb)):
                if x is not None:logical['raw_inline']+=len(blob);raw_ids.add(x)
            a.execute('INSERT INTO journal VALUES(?,?,?,?,?,?,?)',(seq,eid,outcome,replayed,env,cb,eb))
            b.execute('INSERT INTO journal VALUES(?,?,?,?,?)',(seq,eid,dig,outcome,replayed))
        for d in sorted(raw_ids|envelope_ids):b.execute('INSERT INTO objects VALUES(?,?)',(d,arc.get(src,d)))
        logical['raw_distinct']=sum(len(arc.get(src,x)) for x in raw_ids);logical['envelope_distinct']=sum(len(arc.get(src,x)) for x in envelope_ids)
        a.commit();b.commit()
    return {'logical':logical,'physical':{'inline_archive_only':inline.stat().st_size,'cas_archive_only':cas.stat().st_size}}
def miniature(path,op):
    arc.initialize(path);claim=b'example claim';source=b'example evidence';s=dict(case='trial',goal=1,revision=1,expected=arc.sha(source))
    obs=dict(op='observe',**s);assign=dict(op='assign',**s,ticket='A',group='A');result=assign|{'op':'result','verdict':1}
    if op!='observe':
        arc.dispatch(path,'obs',obs,claim,source,'fixture')
        arc.dispatch(path,'cfg',dict(op='configure',stage=1,cap=1,required=1))
    if op=='result':arc.dispatch(path,'assign',assign)
    return (obs,claim,source,'fixture') if op=='observe' else (assign,None,None,None) if op=='assign' else (result,None,None,None)
def crash_trials(out):
    checks=[]
    for op in ('observe','assign','result'):
        for fault,code in [('before',73),('after',74)]:
            for n in range(2):
                path=out/f'crash-{op}-{fault}-{n}.db';e,c,b,pr=miniature(path,op)
                arg=json.dumps([e,c.decode() if c is not None else None,b.decode() if b is not None else None,pr])
                child=subprocess.run([sys.executable,__file__,'crash',str(path),arg,fault],capture_output=True);assert child.returncode==code
                before=arc.archive_manifest(path);first=arc.dispatch(path,'step',e,c,b,pr);again=arc.dispatch(path,'step',e,c,b,pr)
                checks.append(dict(op=op,fault=fault,n=n,exit=code,before=before,first=first,again=again,final=arc.archive_manifest(path),tables=auth.snapshot(path)))
    return checks
def corruption_trials(out):
    controls={}
    for mode in ('delete','mutate'):
        path=out/f'corrupt-{mode}.db';e,_,_,_=miniature(path,'result')
        with closing(board.connect(path)) as db:
            if mode=='delete':db.execute('DELETE FROM objects WHERE digest=?',(e['expected'],))
            else:db.execute('UPDATE objects SET data=? WHERE digest=?',(b'bad',e['expected']))
        result=arc.dispatch(path,'blocked',e);controls[mode]=result['outcome']=='archive-corrupt' and not auth.snapshot(path)['publications']
        try:arc.replay(path,out/f'bad-replay-{mode}.db')
        except ValueError:controls[mode+'-replay']=True
        else:controls[mode+'-replay']=False
    return controls
if __name__=='__main__':
    a=argparse.ArgumentParser();sp=a.add_subparsers(dest='cmd',required=True);r=sp.add_parser('run');r.add_argument('prep',type=Path);r.add_argument('scores',type=Path);r.add_argument('out',type=Path);c=sp.add_parser('crash');c.add_argument('db');c.add_argument('event');c.add_argument('point');z=a.parse_args()
    if z.cmd=='run':run(z.prep,z.scores,z.out)
    else:
        e,c,b,pr=json.loads(z.event);arc.dispatch(z.db,'step',e,c.encode() if c is not None else None,b.encode() if b is not None else None,pr,z.point)
