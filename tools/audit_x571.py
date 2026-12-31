"""Independent source/immutable patch oracle plus transactional trace reconstruction."""
import collections,hashlib,json,sys,time
from pathlib import Path
from tools.audit_x570 import hook,admit,oracle,h,sem

def load(root):
    pins=[('spec_tests.json','c160535b340f7c21388a463616ef0bfb4db5f9ca',4031),('tests.json','ae1f7f02b66f3f924b21efcd3ce42b28296a024e',18707)]
    src={};inventory=[];rows=[]
    for name,sha,n in pins:
        raw=(root/name).read_bytes();assert len(raw)==n and hashlib.sha1(f'blob {n}\0'.encode()+raw).hexdigest()==sha
        data=json.loads(raw,object_pairs_hook=hook);src[name]=dict(rows=len(data),sha256=hashlib.sha256(raw).hexdigest())
        for i,r in enumerate(data):
            status=admit(r);inventory.append([name,i,status])
            if status=='eligible':rows.append((name,i,r))
    return src,inventory,rows
def binding(scope,src,r):
    return dict(scope=scope,source=src,epoch=0,doc=h(r['doc']),plan=h([r['doc'],r['patch']]),request='job',program='pointer-v1')
def view(scope,src,r,n=None,settled=False,revision=False):
    patch=r['patch'] if n is None else r['patch'][:n]
    prefix={**r,'patch':patch}
    res,doc=oracle(prefix)
    events=res['events'];cursor=sum(e['after'] is not None for e in events)
    status='failed' if not res['ok'] else ('ready' if cursor==len(r['patch']) else 'working')
    assert not settled or status=='ready'
    receipt=None
    if settled:
        b=binding(scope,src,r)
        c=h(dict(binding=b,cursor=cursor,staged=h(doc)))
        body=dict(binding=b,claim=c,events=h(events),result=h(doc),new_epoch=1)
        receipt=dict(body=body,sha=h(body))
    current=['revision:'+src if revision else src,1 if settled or revision else 0,h(doc) if settled else h(r['doc'])]
    return dict(status=status,cursor=cursor,staged=h(doc),events=events,current=current,receipt=receipt)
def case(scope,src,r):
    result,doc=oracle(r);normal=view(scope,src,r,settled=result['ok'])
    names=['scope','source','epoch','doc','plan','request','cursor','staged']
    controls=[[n,'hold'] for n in names]+[['start-plan','hold']]+[['settle-'+n,'hold'] for n in names]
    return dict(normal=normal,stale=view(scope+':stale',src,r,revision=True),active=view(scope+':active',src,r,n=0,revision=True),controls=controls,disposition='first' if result['ok'] else 'hold',replay='historical' if result['ok'] else 'hold',stale_stage='hold',stale_settle='hold')
def audit(root,paths):
    t=time.process_time();src,inventory,rows=load(root);records=[];mismatch=[]
    for f,i,r in rows:
        res,doc=oracle(r)
        if ('error' in r and res['ok']) or ('expected' in r and (not res['ok'] or sem(doc)!=sem(r['expected']))):mismatch.append([f,i])
        records.append([f,i,case(f+':'+str(i),src[f]['sha256'],r)])
    f,i,r=next((f,i,r) for f,i,r in rows if oracle(r)[0]['ok'] and len(r['patch'])>1)
    crash_case=[f,i];scope=f+':'+str(i);s=src[f]['sha256'];normal=view(scope,s,r,settled=True)
    init=view(scope,s,r,n=0);ready=view(scope,s,r);first=view(scope,s,r,n=1)
    crashes=[['stage-before',71,init,init,'first',normal],['stage-after',72,init,first,'first',normal],['settle-before',73,ready,ready,'first',normal],['settle-after',74,ready,normal,'historical',normal]]
    f,i,r=next((f,i,r) for f,i,r in rows if oracle(r)[0]['ok'] and oracle(r)[0]['result']!=h(r['doc']))
    syn_case=[f,i];bad={**r,'patch':r['patch']+[{'op':'test','path':'','value':False if oracle(r)[1] is None else None}]}
    synthetic=case('synthetic:'+f+':'+str(i),src[f]['sha256'],bad)
    stored=sum(x[2]['normal']['receipt'] is not None for x in records)
    canon=dict(source=src,inventory=inventory,records=records,synthetic=synthetic,synthetic_case=syn_case,crashes=crashes,crash_case=crash_case,stored=stored,jobs=(len(rows)+1)*3)
    runs=[]
    for p in paths:
        o=json.loads(p.read_text());assert o['canonical']==canon and o['digest']==h(canon)
        runs.append({k:v for k,v in o.items() if k!='canonical'})
    cases=[x[2] for x in records]+[synthetic]
    counts=dict(eligible=len(rows),success=stored,errors=len(rows)-stored,normal_steps=sum(len(x['normal']['events']) for x in cases),stale_settle_holds=len(cases),stale_stage_holds=len(cases),active_revision_holds=len(cases),malformed_holds=sum(len(x['controls']) for x in cases),actual_exits_per_arm=4,stored=stored,jobs=canon['jobs'],synthetic_changed_prefix=synthetic['normal']['staged']!=synthetic['normal']['current'][2])
    gates=[len(rows)==42 and not mismatch,counts['synthetic_changed_prefix'] and synthetic['normal']['receipt'] is None,all(x['stale']['receipt'] is None and x['active']['receipt'] is None for x in cases),len(crashes)==4,len(runs)==2 and runs[0]['digest']==runs[1]['digest'],max(x['wall'] for x in runs)<=180]
    return dict(gates=gates,stats=counts,source=src,mismatch=mismatch,crash_case=crash_case,synthetic_case=syn_case,canonical_sha256=h(canon),runs=runs,audit_cpu=time.process_time()-t)
if __name__=='__main__':print(json.dumps(audit(Path(sys.argv[1]),[Path(x) for x in sys.argv[2:]]),indent=2))
