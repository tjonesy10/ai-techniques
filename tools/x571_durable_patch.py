"""Actual SQLite batch stage, revision fence, exits and replay."""
import copy,json,multiprocessing,resource,sys,tempfile,time
from pathlib import Path
import numpy as np
from runtime import durable_patch as rt,recurrent_pointer as rp
from tools.x570_pointer_patch import load
from tools.audit_x570 import oracle

def decoder(arm):
    if arm=='direct':return rp.decode_direct
    bank=rp.compile_bank(np.float32)
    return lambda p:rp.decode_recurrent(p,bank)
def state(db,scope):
    a=rt.current(db,scope);return [a['source'],a['epoch'],rp.digest(a['doc'])]
def view(db,scope,req):
    j=rt.get_job(db,scope,req)
    return dict(status=j['status'],cursor=j['cursor'],staged=rp.digest(j['staged']),events=j['events'],current=state(db,scope),receipt=rt.get_receipt(db,scope,req))
def init(db,scope,src,r):
    rt.initialize(db,scope,src,r['doc'])
    b=rt.binding(scope,src,0,r['doc'],r['patch'],'job')
    assert rt.start(db,b,r['doc'],r['patch'])=='first'
    return b
def altered(c,name):
    p=copy.deepcopy(c['body'])
    if name in ('scope','source','epoch','doc','plan','request'):
        p['binding'][name]=p['binding'][name]+1 if name=='epoch' else 'bad'
    elif name=='cursor':p['cursor']+=1
    else:p['staged']='bad'
    return dict(body=p,sha=rp.digest(p))
NAMES=('scope','source','epoch','doc','plan','request','cursor','staged')
def finish(db,scope,decode,verify_initial,probe=None):
    while True:
        j=rt.get_job(db,scope,'job')
        if j['status']!='working':return j
        c=rt.claim(j)
        result=rt.stage(db,scope,'job',c,decode)
        assert result in ('working','ready','failed') and state(db,scope)==verify_initial
def run_case(db,scope,src,r,decode):
    b=init(db,scope,src,r);initial=state(db,scope);c=rt.claim(rt.get_job(db,scope,'job'))
    controls=[[name,rt.stage(db,scope,'job',altered(c,name),decode)] for name in NAMES]
    assert all(x[1]=='hold' for x in controls) and state(db,scope)==initial
    assert rt.start(db,b,r['doc'],r['patch']+[{'op':'test','path':'','value':None}])=='hold'
    controls.append(['start-plan','hold'])
    j=finish(db,scope,decode,initial)
    c=rt.claim(j)
    for name in NAMES:
        s,receipt=rt.settle(db,scope,'job',altered(c,name));assert s=='hold' and receipt is None
        controls.append(['settle-'+name,s])
    disposition,receipt=rt.settle(db,scope,'job',c)
    expected='first' if j['status']=='ready' else 'hold'
    assert disposition==expected
    assert rt.start(db,b,r['doc'],r['patch'])=='existing'
    after=state(db,scope)
    assert rt.settle(db,scope,'job',c)==(('historical',receipt) if receipt else ('hold',None))
    assert state(db,scope)==after
    normal=view(db,scope,'job')
    stale_scope=scope+':stale'
    init(db,stale_scope,src,r);original=state(db,stale_scope)
    sj=finish(db,stale_scope,decode,original)
    rt.advance_same(db,stale_scope,'revision:'+src)
    sc=rt.claim(sj);ss=rt.stage(db,stale_scope,'job',sc,decode)
    sd,sr=rt.settle(db,stale_scope,'job',sc)
    assert ss==sd=='hold' and sr is None
    stale=view(db,stale_scope,'job')
    active_scope=scope+':active'
    init(db,active_scope,src,r)
    ac=rt.claim(rt.get_job(db,active_scope,'job'))
    rt.advance_same(db,active_scope,'revision:'+src)
    assert rt.stage(db,active_scope,'job',ac,decode)=='hold'
    active=view(db,active_scope,'job')
    assert active['cursor']==0 and active['status']=='working' and active['receipt'] is None
    return dict(normal=normal,stale=stale,active=active,controls=controls,disposition=disposition,replay='historical' if receipt else 'hold',stale_stage=ss,stale_settle=sd)
def child(path,scope,arm,mode):
    db=rt.connect(path);j=rt.get_job(db,scope,'job');c=rt.claim(j)
    kind,phase=mode.split('-')
    if kind=='stage':rt.stage(db,scope,'job',c,decoder(arm),phase)
    else:rt.settle(db,scope,'job',c,phase)
def run_crashes(root,scope,src,r,arm,normal):
    out=[];decode=decoder(arm)
    for mode,code in [('stage-before',71),('stage-after',72),('settle-before',73),('settle-after',74)]:
        path=root/(arm+'-'+mode+'.db');db=rt.connect(path);rt.setup(db);init(db,scope,src,r)
        initial=state(db,scope)
        if mode.startswith('settle'):finish(db,scope,decode,initial)
        pre=view(db,scope,'job');db.close()
        p=multiprocessing.get_context('fork').Process(target=child,args=(path,scope,arm,mode));p.start();p.join(10)
        if p.is_alive():p.kill();p.join();raise RuntimeError('timeout')
        assert p.exitcode==code
        db=rt.connect(path);resumed=view(db,scope,'job')
        if mode.endswith('before'):assert resumed==pre
        elif mode.startswith('stage'):assert resumed['cursor']==pre['cursor']+1 and resumed['current']==initial
        else:assert resumed['receipt']==normal['receipt'] and resumed['current']==normal['current']
        if not resumed['receipt']:finish(db,scope,decode,initial)
        j=rt.get_job(db,scope,'job');disposition,receipt=rt.settle(db,scope,'job',rt.claim(j))
        assert receipt==normal['receipt'] and view(db,scope,'job')==normal
        assert db.execute('SELECT count(*) FROM receipts').fetchone()==(1,)
        out.append([mode,code,pre,resumed,disposition,view(db,scope,'job')]);db.close()
    return out
def main(root,out,reverse):
    t0=time.perf_counter();cpu=time.process_time();src,inventory,cases=load(root)
    ordered=sorted(cases,key=lambda x:(x[0],x[1]))
    multi=next((f,i,r) for f,i,r in ordered if len(r['patch'])>1 and oracle(r)[0]['ok'])
    changed=next((f,i,r) for f,i,r in ordered if oracle(r)[0]['ok'] and oracle(r)[0]['result']!=rp.digest(r['doc']))
    f,i,r=changed;final=oracle(r)[1];bad=copy.deepcopy(r);bad['patch']=r['patch']+[{'op':'test','path':'','value':False if final is None else None}]
    arms=[];timings={}
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp)
        for arm in (['recurrent','direct'] if reverse else ['direct','recurrent']):
            ta=time.process_time();ca=resource.getrusage(resource.RUSAGE_CHILDREN);decode=decoder(arm)
            db=rt.connect(d/(arm+'.db'));rt.setup(db);records=[]
            for f,i,r in (list(reversed(ordered)) if reverse else ordered):
                scope=f+':'+str(i)
                records.append([f,i,run_case(db,scope,src[f]['sha256'],r,decode)])
            f,i,r=changed;synthetic=run_case(db,'synthetic:'+f+':'+str(i),src[f]['sha256'],bad,decode)
            assert synthetic['normal']['receipt'] is None and synthetic['normal']['staged']!=rp.digest(bad['doc'])
            f,i,r=multi;normal=next(x[2]['normal'] for x in records if x[:2]==[f,i])
            crashes=run_crashes(d,f+':'+str(i),src[f]['sha256'],r,arm,normal)
            n=db.execute('SELECT count(*) FROM receipts').fetchone()[0]
            jobs=db.execute('SELECT count(*) FROM jobs').fetchone()[0];db.close()
            canon=dict(source=src,inventory=inventory,records=sorted(records),synthetic=synthetic,synthetic_case=list(changed[:2]),crashes=crashes,crash_case=list(multi[:2]),stored=n,jobs=jobs)
            arms.append(canon)
            cb=resource.getrusage(resource.RUSAGE_CHILDREN)
            timings[arm]=dict(cpu=time.process_time()-ta,child_cpu=cb.ru_utime+cb.ru_stime-ca.ru_utime-ca.ru_stime)
        assert arms[0]==arms[1]
    canon=arms[0]
    out.write_text(json.dumps(dict(canonical=canon,digest=rp.digest(canon),timings=timings,wall=time.perf_counter()-t0,cpu=time.process_time()-cpu,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]=='reverse')
