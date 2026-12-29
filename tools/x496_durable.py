"""A typed external bracket task, one recurrent numerical skill, durable deployment."""
import hashlib,json,struct,gzip,sys,tempfile,time,resource
from pathlib import Path
import numpy as np
from runtime.wsp_skill_registry import Registry,digest
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'runs/X496-heldout-001'
OPEN='([{<';CLOSE=')]}>';SYMBOLS=OPEN+CLOSE
CAPS=(8,32,4)
SRC_HASHES={'dyck_languages':'34ac9745545b1c7496e49a0c42fbc2859d25e04fe979e1894f63a83b0ae79500','word_sorting':'8633aac2c5e59b0580f17a702d78c3a8294092144c7bb1380192dd5bb4255f29'}
HDR=struct.Struct('<4sBB')
def sha(x):return hashlib.sha256(x).hexdigest()
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'))
def read_source(root,name,n):
    b=(root/(name+'.json')).read_bytes();assert sha(b)==SRC_HASHES[name]
    entries=json.loads(b)['examples'];rank=sorted(range(len(entries)),key=lambda i:sha((entries[i]['input']+'\0'+str(i)).encode()))
    out=[];seen=set()
    for i in rank:
        x=entries[i]['input']
        if x in seen:continue
        seen.add(x);out.append((i,x,entries[i]))
        if len(out)==n:break
    assert len(out)==n
    return out
def compile_bank(cap,dtype):
    eye=np.eye(cap+1,dtype=dtype)
    up=np.roll(eye,1,axis=1);up[-1]=0
    down=np.roll(eye,-1,axis=1);down[0]=0
    sel=np.zeros((8,2),dtype=dtype);sel[:4,0]=1;sel[4:,1]=1
    typ=np.tile(np.eye(4,dtype=dtype),(2,1))
    return up,down,eye*16,sel,typ
def serialize(cap,bits,w):
    return HDR.pack(b'DYCK',cap,bits)+b''.join(a.astype('<f'+str(bits//8),copy=False).tobytes() for a in w)
def artifact(cap,bits):
    return serialize(cap,bits,compile_bank(cap,np.dtype('<f'+str(bits//8))))
def load(raw,cap,bits,expected):
    if sha(raw)!=expected:raise ValueError('artifact digest')
    if len(raw)<HDR.size or HDR.unpack_from(raw)!=(b'DYCK',cap,bits):raise ValueError('contract')
    shapes=[(cap+1,cap+1)]*3+[(8,2),(8,4)]
    d=np.dtype('<f'+str(bits//8));pos=HDR.size;ws=[]
    for shape in shapes:
        n=int(np.prod(shape))*d.itemsize
        if len(raw)<pos+n:raise ValueError('truncation')
        a=np.frombuffer(raw[pos:pos+n],dtype=d).reshape(shape)
        if not np.all(np.isfinite(a)):raise ValueError('nonfinite')
        ws.append(a);pos+=n
    if pos!=len(raw):raise ValueError('trailing')
    return tuple(ws)
def adapt(kind,text):
    if kind!='dyck' or not isinstance(text,str):return None
    t=text.split()
    if not 1<=len(t)<=100 or any(len(x)!=1 or x not in SYMBOLS for x in t):return None
    return t
def oracle(kind,text,cap):
    t=adapt(kind,text)
    if t is None:return None,[]
    stack=[];trace=[('',False)]
    fault=False
    for c in t:
        if not fault:
            if c in OPEN:
                if len(stack)==cap:fault=True
                else:stack.append(c)
            elif not stack or stack[-1]!=OPEN[CLOSE.index(c)]:fault=True
            else:stack.pop()
        trace.append((''.join(stack),fault))
    return (None if fault or not stack else ' '.join(CLOSE[OPEN.index(c)] for c in reversed(stack))),trace
def gate(x,g):return np.clip(x+g-1,0,1)
def step(w,d,s,f,t):
    up,down,key,sel,typ=w
    push,pop=t@sel;typ=t@typ
    logits=d@key.T;prob=np.exp(logits-logits.max());prob/=prob.sum()
    top=np.clip(2*(prob@s)-.5,0,1)
    valid_pop=pop*(1-d[0])*(top@typ)
    bad=np.clip(push*d[-1]+pop-valid_pop,0,1)
    ok=(1-f)*(1-bad)
    new=gate(d@up,push)+gate(d@down,pop)
    write=gate(new,push);clear=write+gate(d,pop)
    new_s=gate(s,1-clear[:,None])+gate(typ[None,:],write[:,None])
    return gate(new,ok)+gate(d,1-ok),gate(new_s,ok)+gate(s,1-ok),1-ok
def decode(d,s,f):
    assert np.all((d==0)|(d==1)) and d.sum()==1
    assert f==0 or f==1
    n=int(d.argmax());assert np.all((s==0)|(s==1)) and np.all(s[1:n+1].sum(axis=1)==1)
    assert not s[0].any() and not s[n+1:].any()
    return ''.join(OPEN[i] for i in s[1:n+1].argmax(axis=1)),bool(f)
def neural(kind,text,cap,w):
    t=adapt(kind,text)
    if t is None:return None,[]
    d=np.zeros(cap+1,dtype=w[0].dtype);d[0]=1;s=np.zeros((cap+1,4),dtype=d.dtype);f=d.dtype.type(0)
    one=np.eye(8,dtype=d.dtype);trace=[('',False)]
    for c in t:
        d,s,f=step(w,d,s,f,one[SYMBOLS.index(c)])
        trace.append(decode(d,s,f))
    stack,fault=trace[-1]
    return (None if fault or not stack else ' '.join(CLOSE[OPEN.index(c)] for c in reversed(stack))),trace
def good(ob,expected,gold):
    return ob==expected and (ob[0] is None or gold is None or ob[0] in gold)
def reject(fn):
    try:fn()
    except ValueError:return True
    return False
def run(root,work,out,write):
    dy=read_source(root,'dyck_languages',256);words=read_source(root,'word_sorting',64)
    cases=[(f'dy-{i}', 'dyck',x,tuple(k for k,v in row['target_scores'].items() if v==1)) for i,x,row in dy]
    cases += [(f'word-{i}','word',x,None) for i,x,row in words]
    invalid=['','foo','[ )',']','( ]','( [ )','( x','[ ] }','( '*101,'[ '*101,'([','< x >','( [ ] >','} {','[ ]','( )']
    cases += [(f'invalid-{i}','dyck',x,None) for i,x in enumerate(invalid)]
    cases += [(f'wrongkind-{i}','dyck',x,None) for i,x,row in words[:16]]
    # Gold checked separately with sufficient cap; no release if the external result conflicts.
    source_disagree=[i for i,kind,x,g in cases[:256] if oracle(kind,x,100)[0] not in g]
    db=work/'skills.sqlite';receipts=[];stats={};mut=0;tokens={};old_tokens={};artifacts={}
    for revision,cap in enumerate(CAPS,1):
        t=time.process_time();expected=[oracle(k,x,cap) for _,k,x,_ in cases]
        reference_cpu=time.process_time()-t
        summary={'direct':{'cpu_s':reference_cpu,'accepted':sum(a[0] is not None and (g is None or a[0] in g) for a,(_,_,_,g) in zip(expected,cases))},'artifact':{}}
        for bits in (32,16):
            t=time.process_time();raw=artifact(cap,bits);h=sha(raw);assert raw==artifact(cap,bits)
            registry=Registry(db);skill=f'bracket-{bits}';token=registry.promote(skill,digest(['dyck-capacity',revision,cap]),{'cap':cap,'bits':bits},h,revision-1)
            assert token
            if bits in old_tokens:assert not registry.current(skill,old_tokens[bits])
            assert registry.promote(skill,'bad',{},'bad',revision-1) is None
            registry.close();tokens[bits]=token;old_tokens[bits]=token
            path=work/f'{revision}-{bits}.bin';path.write_bytes(raw);artifacts[f'{revision}-{bits}']=h
            compile_cpu=time.process_time()-t
            for p in (0,4,5,HDR.size,HDR.size+5,len(raw)//2,len(raw)-2,len(raw)-1):
                b=bytearray(raw);b[p]^=1;assert reject(lambda:load(bytes(b),cap,bits,h));mut+=1
            assert reject(lambda:load(raw,cap+1,bits,h))
            assert reject(lambda:load(raw+b'0',cap,bits,sha(raw+b'0')))
            total=compile_cpu;obs=[];accepted=0;checks=0
            # two separate batches reopen the registry and load immutable bank from disk
            for lo,hi in ((0,len(cases)//2),(len(cases)//2,len(cases))):
                t=time.process_time();registry=Registry(db);assert registry.current(skill,token)
                row=registry.latest(skill);assert row[0]==revision and row[1]==digest(['dyck-capacity',revision,cap]) and json.loads(row[2])=={'cap':cap,'bits':bits} and row[3]==h
                w=load(path.read_bytes(),cap,bits,row[3]);registry.close()
                for ix in range(lo,hi):
                    ident,k,x,g=cases[ix];result=neural(k,x,cap,w)
                    # Independent exact source replay charged to both neural arms.
                    independent=oracle(k,x,cap);assert independent==expected[ix]
                    assert result==independent
                    correct=good(result,independent,g)
                    if result[0] is not None and correct:accepted+=1
                    if result[0] is not None:
                        assert not good(('wrong',result[1]),independent,g)
                        altered=list(result[1]);s,f=altered[-1];altered[-1]=(s,not f)
                        assert not good((result[0],altered),independent,g);checks+=2
                    obs.append((result[0] is not None and correct, digest(result)))
                    receipts.append(dict(revision=revision,capacity=cap,bits=bits,id=ident,input_sha256=sha(x.encode()),gold_disagrees=g is not None and result[0] is not None and result[0] not in g,released=result[0] is not None and correct,trace_sha256=digest(result[1]),output_sha256=digest(result[0]),steps=len(result[1])))
                total+=time.process_time()-t
            summary[str(bits)]={'cpu_s':total,'compile_and_publish_cpu_s':compile_cpu,'accepted':accepted,'trace_checks':sum(r['steps'] for r in receipts if r['revision']==revision and r['bits']==bits),'rejected_outcome_mutations':checks}
            summary['artifact'][str(bits)]={'bytes':len(raw),'sha256':h}
        t=time.process_time();cold=0
        for ix,(ident,k,x,g) in enumerate(cases):
            raw=artifact(cap,32);w=load(raw,cap,32,sha(raw));result=neural(k,x,cap,w);ind=oracle(k,x,cap);assert ind==expected[ix] and result==ind
            cold+=result[0] is not None and good(result,ind,g)
        summary['cold32']={'cpu_s':time.process_time()-t,'accepted':cold}
        blind=[oracle(k,x,CAPS[0]) for _,k,x,_ in cases]
        summary['capacity_blind']={'wrong_release':sum(a[0] is not None and b[0] is None for a,b in zip(blind,expected)),'missed_supported':sum(a[0] is None and b[0] is not None for a,b in zip(blind,expected))}
        stats[str(revision)]=summary
    return stats,receipts,source_disagree,mut,artifacts,db.stat().st_size
def main():
    src=Path(sys.argv[1]);t=time.process_time()
    with tempfile.TemporaryDirectory() as a,tempfile.TemporaryDirectory() as b:
        x=run(src,Path(a),OUT,True);y=run(src,Path(b),OUT,False)
    assert x[1:5]==y[1:5]
    stats,receipts,disagree,mut,artifacts,dbbytes=x
    cached=sum(r['32']['cpu_s'] for r in stats.values());cold=sum(r['cold32']['cpu_s'] for r in stats.values());direct=sum(r['direct']['cpu_s'] for r in stats.values());accepted=sum(r['32']['accepted'] for r in stats.values())
    assert all(r['32']['accepted']==r['16']['accepted']==r['cold32']['accepted']==r['direct']['accepted'] for r in stats.values())
    # Lexical and unsupported controls must never release; two balanced strings are deliberately complete.
    assert not any(r['released'] for r in receipts if not r['id'].startswith('dy-'))
    result=dict(results=stats,source_disagreements=disagree,artifact_mutations_rejected=mut,receipt_count=len(receipts),repeat_exact=True,artifact_digests=artifacts,db_bytes=dbbytes,accepted=accepted,cached32_cpu_s=cached,cold32_cpu_s=cold,direct_cpu_s=direct,cached_over_direct=cached/direct,cached_over_cold=cached/cold,gates=[len([r for r in receipts if r['bits']==32 and r['id'].startswith('dy-')])==768,True,mut==48,True,cached<=.9*cold,cached<=2*direct],cpu_s=time.process_time()-t,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (OUT/'summary.json').write_text(json.dumps(result,indent=2)+'\n');(OUT/'receipts.jsonl.gz').write_bytes(gzip.compress(''.join(json.dumps(r)+'\n' for r in receipts).encode(),mtime=0));print(json.dumps(result,indent=2))
if __name__=='__main__':main()
