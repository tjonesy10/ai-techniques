"""Independent row quarantine, pointer scanner, immutable patch and receipt oracle."""
import hashlib,json,re,sys,time
from pathlib import Path

def h(v):
    return hashlib.sha256(json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False).encode()).hexdigest()
class Duplicate: pass
def hook(fields):
    keys=[k for k,v in fields]
    return Duplicate() if len(keys)!=len(set(keys)) else dict(fields)
def invalid(obj):
    if isinstance(obj,Duplicate):return True
    if isinstance(obj,list):return any(map(invalid,obj))
    if isinstance(obj,dict):return any(map(invalid,obj.values()))
    return False
def admit(r):
    if invalid(r):return 'duplicate'
    if type(r)!=dict:return 'not-object'
    if r.get('disabled',False):return 'disabled'
    if 'doc' not in r or 'patch' not in r or type(r['patch'])!=list or not {'expected','error'}.intersection(r):return 'missing-fields'
    if len(r['patch'])==0:return 'empty'
    for op in r['patch']:
        if type(op)!=dict or op.get('op') not in {'test','replace','remove'}:return 'unsupported-op'
        if type(op.get('path'))!=str or (op['op']!='remove' and 'value' not in op):return 'invalid-fields'
        if op['op']=='remove' and len(op['path'])==0:return 'root-remove'
    return 'eligible'
def scan(path):
    if not path:return []
    if path[0]!='/':raise ValueError
    tokens=[''];i=1
    while i<len(path):
        c=path[i]
        if c=='/':tokens.append('')
        elif c=='~':
            i+=1
            if i>=len(path) or path[i] not in '01':raise ValueError
            tokens[-1]+='~' if path[i]=='0' else '/'
        else:tokens[-1]+=c
        i+=1
    return tokens
def key(d,s):
    if type(d)==dict:
        if s not in d:raise ValueError
        return s
    if type(d)==list:
        if not s or any(c not in '0123456789' for c in s) or (s[0]=='0' and len(s)>1):raise ValueError
        j=int(s)
        if not 0<=j<len(d):raise ValueError
        return j
    raise ValueError
def get(d,parts):
    if not parts:return d
    return get(d[key(d,parts[0])],parts[1:])
def change(d,parts,kind,value):
    if not parts:
        assert kind=='replace'
        return value
    k=key(d,parts[0])
    if len(parts)==1 and kind=='remove':
        if type(d)==dict:return {x:y for x,y in d.items() if x!=k}
        return d[:k]+d[k+1:]
    new=change(d[k],parts[1:],kind,value)
    if type(d)==dict:return {x:(new if x==k else y) for x,y in d.items()}
    return [new if i==k else v for i,v in enumerate(d)]
def sem(v):
    if type(v)==dict:return ('object',tuple((k,sem(a)) for k,a in sorted(v.items())))
    if type(v)==list:return ('array',tuple(map(sem,v)))
    if type(v) in (int,float):return ('number',v)
    return (type(v).__name__,v)
def oracle(row):
    doc=row['doc'];events=[];checks=[];ok=True
    for i,op in enumerate(row['patch']):
        before=h(doc);parts=None
        try:
            parts=scan(op['path']);value=get(doc,parts)
        except ValueError:
            events.append(dict(index=i,before=before,tokens=None if parts is None else h(parts),obs=None,after=None));ok=False;break
        p=dict(doc=before,index=i,path=op['path'],tokens=parts,target=h(value))
        checks.extend([i,f,True] for f in ('doc','index','path','target','tokens'))
        if op['op']=='test':
            if sem(value)!=sem(op['value']):
                events.append(dict(index=i,before=before,tokens=h(parts),obs=h(p),after=None));ok=False;break
        else:doc=change(doc,parts,op['op'],op.get('value'))
        checks.append([i,'next-index',True])
        if before!=h(doc):checks.append([i,'stale',True])
        events.append(dict(index=i,before=before,tokens=h(parts),obs=h(p),after=h(doc)))
    return dict(ok=ok,result=h(doc) if ok else None,events=events,controls=checks),doc
def audit(root,paths):
    t=time.process_time();source={};inventory=[];records=[];mismatch=[];stats=dict(eligible=0,quarantined=0,success=0,error=0,steps=0,controls=0,stale=0,multistep_success=0,escaped_addresses=0)
    hashes=[('spec_tests.json','c160535b340f7c21388a463616ef0bfb4db5f9ca',4031),('tests.json','ae1f7f02b66f3f924b21efcd3ce42b28296a024e',18707)]
    for name,sha,n in hashes:
        b=(root/name).read_bytes();assert len(b)==n and hashlib.sha1(b'blob '+str(n).encode()+b'\0'+b).hexdigest()==sha
        rows=json.loads(b,object_pairs_hook=hook);source[name]=dict(sha256=hashlib.sha256(b).hexdigest(),rows=len(rows))
        for i,r in enumerate(rows):
            reason=admit(r);inventory.append([name,i,reason])
            if reason=='duplicate':stats['quarantined']+=1
            if reason!='eligible':continue
            stats['eligible']+=1;out,doc=oracle(r);records.append([name,i,out]);stats['success' if out['ok'] else 'error']+=1
            if ('error' in r and out['ok']) or ('expected' in r and (not out['ok'] or sem(r['expected'])!=sem(doc))):mismatch.append([name,i])
            if out['ok'] and len(r['patch'])>1:stats['multistep_success']+=1
            stats['steps']+=len(out['events']);stats['controls']+=len(out['controls'])
            stats['stale']+=sum(c[1]=='stale' for c in out['controls'])
            stats['escaped_addresses']+=sum(bool(e['obs'] and re.search(r'~[01]',op['path'])) for op,e in zip(r['patch'],out['events']))
    # State law independent of matrix constructor.
    transitions=[]
    for state in range(4):
        for c in range(5):
            if state==3:n,e=3,0
            elif state==0:n,e=(1,1) if c==0 else (3,0)
            elif state==2:n,e={2:(1,4),3:(1,3)}.get(c,(3,0))
            else:n,e={0:(1,1),1:(2,0)}.get(c,(1,2))
            transitions.append([state,c,n,e])
    canonical=dict(source=source,inventory=inventory,transitions=transitions,records=sorted(records))
    runs=[]
    for path in paths:
        r=json.loads(path.read_text());assert r['canonical']==canonical and r['digest']==h(canonical)
        runs.append({k:v for k,v in r.items() if k!='canonical'})
    gates=[len(source)==2 and stats['eligible']>0 and len(inventory)==sum(x['rows'] for x in source.values()),True,not mismatch and stats['multistep_success']>0 and stats['escaped_addresses']>0,all(c[2] for _,_,r in records for c in r['controls']) and stats['stale']>0,len(runs)==2 and runs[0]['digest']==runs[1]['digest'],max(x['wall'] for x in runs)<=180]
    return dict(gates=gates,source=source,inventory=inventory,stats=stats,mismatch=mismatch,runs=runs,canonical_sha256=h(canonical),economic_eligible=all(x['recurrent_cpu']<=x['direct_cpu'] for x in runs),audit_cpu=time.process_time()-t)
if __name__=='__main__':print(json.dumps(audit(Path(sys.argv[1]),[Path(p) for p in sys.argv[2:]]),indent=2))
