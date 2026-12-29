import copy,gzip,hashlib,json,random,sys,time
from pathlib import Path
import numpy as np
from tools.audit_x460_wsp_conformance import WORDS,labeled_bank,small_bank,sig,counter
MODES=('stale','blind','cold','guarded')
def replay(pred,sources,carry):
    ids=np.arange(len(pred));used=set()
    for r in carry:
        q=r['scope'];used.add(q);ids=ids[pred[ids,q]==r['value']]
    trail=[]
    while len(ids)>1:
        counts=np.count_nonzero(pred[ids],axis=0);q=max((x for x in range(127) if x not in used),key=lambda j:(min(counts[j],len(ids)-counts[j]),-j))
        if min(counts[q],len(ids)-counts[q])==0:break
        r=sources[q];used.add(q);ids=ids[pred[ids,q]==r['value']];trail.append(r)
    return ids,trail
def artifact(m):
    # Independently reconstruct the exact deployment tensors from its table.
    table=m['table'] if len(m['table'])>1 else m['table']*2
    out=m['outputs'] if len(m['outputs'])>1 else m['outputs']*2
    s=len(table);a=3;p=25;c=s+p+1;n=s*a+2*p+1
    q=np.zeros((c,p),np.float32);k=np.zeros((p+a,p),np.float32);v=np.zeros((p+a,a),np.float32)
    f=np.zeros((c+a,n),np.float32);b=np.zeros(n,np.float32);z=np.zeros((n,c),np.float32)
    for j in range(p):q[s+j,j]=12;k[j,j]=1
    for j in range(a):v[p+j,j]=1
    for state,row in enumerate(table):
        for x,next_state in enumerate(row+[state]):
            j=state*a+x;f[state,j]=1;f[c+x,j]=1;b[j]=-1;z[j,next_state]=1
    for j in range(p):
        x=s*a+2*j;f[s+j,x:x+2]=1;f[c+2,x]=-1;f[c+2,x+1]=1;b[x+1]=-1
        z[x,s+min(j+1,p-1)]=1;z[x+1,s+j]=1
    f[c+2,-1]=z[-1,-1]=1
    h=hashlib.sha256();h.update(json.dumps([s,a,p]).encode())
    for t in (q,k,v,f,b,z):
        h.update(str(t.dtype).encode());h.update(str(t.shape).encode());h.update(t.tobytes())
    return hashlib.sha256((h.hexdigest()+json.dumps(out)).encode()).hexdigest()
def audit_case(r,pred):
    i=r['index'];old=r['old'];new=r['new'];bound=i<48
    assert r['bound']==bound and r['old_artifact']==artifact(old)
    if i<18:
        k=random.Random(4636000+i).randrange(4);assert new==dict(table=old['table'],outputs=[v^(j==k) for j,v in enumerate(old['outputs'])])
    elif i<36:
        choices=[(p,s,v) for p in range(4) for s in range(2) for v in range(4) if old['table'][p][s]!=v];random.Random(4636000+i).shuffle(choices)
        for p,s,v in choices:
            m=copy.deepcopy(old);m['table'][p][s]=v
            if counter(m,old) is not None:assert m==new;break
        else:raise AssertionError('no mutation')
    elif i<48:assert new==old
    else:
        pat=('0001','0010','0100','0111','1000','1011','1101','1110')[i-48]
        assert all(y==int(pat in ''.join(map(str,w))) for w,y in zip(WORDS,sig(new)))
    truth=sig(new);prior=[dict(scope=q,revision=1,value=y) for q,y in enumerate(sig(old))]
    current=[dict(scope=q,revision=2 if q%7==0 or y!=prior[q]['value'] else 1,value=y) for q,y in enumerate(truth)]
    assert r['prior']==prior and r['current']==current
    for x in current:
        fields=[x[k] for k in ('scope','revision','value')]
        assert r['manifest'][str(x['scope'])]==[x['revision'],hashlib.sha256(json.dumps(fields,separators=(',',':')).encode()).hexdigest()]
    ids,first=replay(pred,prior,[]);assert len(ids)==1 and tuple(pred[ids[0]])==sig(old) and first==r['first']
    retained=[x for x in first if x==current[x['scope']]];totals={};count=0
    rng=random.Random(4639000+i);panel=[[rng.randrange(2) for _ in range(n)] for n in (8,12,16,24) for _ in range(2)];assert panel==r['panel']
    for mode in MODES:
        a=r['arms'][mode]
        if mode=='stale':
            expected=sig(old);left=1;carry=[];trail=[]
        else:
            carry=first if mode=='blind' else retained if mode=='guarded' else []
            ids,trail=replay(pred,current,carry);left=len(ids);expected=tuple(pred[ids[0]]) if left==1 else None
        assert a['left']==left and a['carry']==carry and a['trail']==trail
        m=a['candidate'];assert (sig(m) if m else None)==expected
        witness=counter(m,new);assert witness==a['witness']
        release=mode=='guarded' and bound and left==1
        assert a['released']==release
        assert a['artifact']==(artifact(m) if mode=='guarded' and m else None)
        if release:
            assert a['bits']==[list(sig(new,[tuple(w[:j]) for j in range(len(w)+1)])) for w in panel];count+=len(panel)
        else:assert a['bits']==[]
        totals[mode]=dict(correct=int(m is not None and witness is None),false=int(witness is not None),hold=int(m is None),reads=len(trail),symbols=sum(len(WORDS[x['scope']]) for x in trail),retained=len(carry),released=int(release))
    return totals,count
def main(path):
    start=time.process_time();raw=gzip.decompress((path/'receipts.json.gz').read_bytes());rows=json.loads(raw);s=json.loads((path/'score.json').read_text());bank=labeled_bank();pred=np.unpackbits(bank,axis=1)[:,:127]
    assert hashlib.sha256(bank.tobytes()).hexdigest()==s['bank_sha256']=='c30d54c953ee537b80b5df80787a0a6162254ef55cfe3c8ee3121a23f0c49bb5'
    _,small=small_bank();low={sig(m) for m in small};banned=set()
    for old in (json.loads(Path('runs/X459-dev-001/fixtures.json').read_text())['fixtures'],*[json.loads(gzip.decompress(Path(f'runs/X{k}-dev-001/receipts.json.gz').read_bytes())) for k in (460,461,462)]):banned.update(sig(x['teacher']) for x in old)
    picked=random.Random(4632026).sample([i for i,row in enumerate(pred) if tuple(row) not in low and tuple(row) not in banned],56)
    assert len(rows)==56;totals={};compiled=0
    for i,r in enumerate(rows):
        assert r['index']==i and sig(r['old'])==tuple(pred[picked[i]])
        g='output' if i<18 else 'transition' if i<36 else 'nochange' if i<48 else 'revoked';assert r['group']==g
        result,n=audit_case(r,pred);compiled+=n
        for m,fields in result.items():
            z=totals.setdefault(g,{}).setdefault(m,{k:0 for k in fields})
            for k,v in fields.items():z[k]+=v
    assert totals=={g:{m:{k:v for k,v in a.items() if k!='cpu_s'} for m,a in modes.items()} for g,modes in s['groups'].items()} and compiled==s['compiled_count']
    rejects=0
    for kind in ('manifest','trace'):
        r=copy.deepcopy(rows[0])
        if kind=='manifest':r['manifest']['0'][1]='0'*64
        else:r['arms']['guarded']['bits'][0][0]^=1
        try:audit_case(r,pred)
        except AssertionError:rejects+=1
        else:raise AssertionError('corruption accepted')
    assert rejects==2 and hashlib.sha256(raw).hexdigest()==s['receipt_sha256']
    (path/'audit.json').write_text(json.dumps(dict(histories=224,compiled=compiled,corruptions_rejected=rejects,totals=totals,cpu_s=time.process_time()-start,receipt_sha256=s['receipt_sha256']),sort_keys=True,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
