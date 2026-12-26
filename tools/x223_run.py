"""Concurrent signed-event receipt races with synchronized live children."""
import copy,hashlib,hmac,json,multiprocessing as mp,pathlib,resource,sys,time
from tools.x221_run import decide
from tools.x222_run import db,init,accept,signed,payload,chain,snapshot
from tools.x218_prepare import blob,sha
def variants(x,keys,kind):
    a=signed(x,keys,x['current']['state_digest'],sha(blob([x['id'],'A'])))
    if kind=='retry':b=copy.deepcopy(a)
    elif kind=='compete':b=signed(x,keys,x['current']['state_digest'],sha(blob([x['id'],'B'])),x['row']['body']+' Alternative observation.')
    elif kind=='collision':b=signed(x,keys,x['current']['state_digest'],a['envelope']['nonce'],x['row']['body']+' Different signed observation.')
    elif kind=='wrong_role':
        b=signed(x,keys,x['current']['state_digest'],sha(blob([x['id'],'B'])))
        b['envelope']['issuer']='unrelated';b['tag']=hmac.digest(keys['unrelated'],blob(b['envelope']),'sha256').hex()
    else:raise ValueError(kind)
    return a,b
def precommit(path,x,preapproved):
    if not preapproved:return 'reject'
    c=db(path)
    try:
        c.execute('BEGIN IMMEDIATE');n=x['envelope']['nonce'];ph=payload(x)
        previous=c.execute('SELECT payload,ack FROM receipt WHERE nonce=?',(n,)).fetchone()
        if previous:c.rollback();return previous[1] if previous[0]==ph else 'reject'
        # Intentional baseline defect: commit previously authorized parent, never revalidate current root.
        root=chain(x['envelope']['state_digest'],x);ack=blob({'nonce':n,'payload':ph,'root':root}).decode()
        c.execute('INSERT INTO log VALUES(?,?)',(n,ph));c.execute('UPDATE state SET root=?',(root,));c.execute('INSERT INTO receipt VALUES(?,?,?)',(n,ph,ack));c.commit();return ack
    finally:c.close()
def child(path,mode,x,keys,barrier,resultfile):
    approved=decide(x,keys)['full'] is not None if mode=='prevalidated' else None
    barrier.wait(timeout=10)
    ack=accept(path,x,keys,'atomic') if mode=='atomic' else precommit(path,x,approved)
    resultfile.write_text(json.dumps(ack))
def run(prep,out):
    start=time.perf_counter();d=json.loads((prep/'visible.json').read_text());y=json.loads((prep/'truth.json').read_text());keys={k:bytes.fromhex(v) for k,v in json.loads((prep/'fixture-keys.json').read_text()).items()}
    selected=sorted((x for x in d if y[x['id']]['variant']=='valid'),key=lambda x:sha(blob(['X222',x['id']])))[:16];out.mkdir(parents=True,exist_ok=False)
    ctx=mp.get_context('fork');records=[]
    for x in selected:
        for kind in ('retry','compete','collision','wrong_role'):
            a,b=variants(x,keys,kind)
            for mode in ('prevalidated','atomic'):
                prefix=x['id']+'-'+kind+'-'+mode;path=out/(prefix+'.db');init(path,x['current']['state_digest']);barrier=ctx.Barrier(2)
                files=[out/(prefix+'-'+str(i)+'.json') for i in range(2)]
                workers=[ctx.Process(target=child,args=(path,mode,item,keys,barrier,file)) for item,file in zip((a,b),files)]
                for p in workers:p.start()
                for p in workers:p.join(10);assert p.exitcode==0
                records.append({'id':x['id'],'kind':kind,'mode':mode,'acks':[json.loads(f.read_text()) for f in files],'final':snapshot(path),'exits':[p.exitcode for p in workers]})
                assert time.perf_counter()-start<120
    (out/'receipts.json').write_bytes(blob(records)+b'\n')
    (out/'timing.json').write_text(json.dumps({'wall_s':time.perf_counter()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'child_peak_rss_kib':resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,'rows':len(records),'child_processes':len(records)*2},indent=2)+'\n')
if __name__=='__main__':run(*map(pathlib.Path,sys.argv[1:]))
