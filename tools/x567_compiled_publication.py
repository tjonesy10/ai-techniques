"""X567 actual concurrent source updates and process exits, local fixture only."""
import argparse,copy,hashlib,json,os,random,resource,select,subprocess,sys,tempfile,time
from pathlib import Path
import numpy as np
from runtime.compiled_publication import Checked,advance,canonical,connect,current,digest,initialize,publish
from tools.x565_affine import load_head,manifest,transform,compile_head,validate,release,PINS

HIST=('stable','same','changed','other','before','after')
def sha(raw):return hashlib.sha256(raw).hexdigest()
def vector(depth,h,alt=False):
    r=random.Random(56700+depth+100*HIST.index(h)+1000*int(alt))
    return np.asarray([r.randint(-16,16) for _ in range(3072)],dtype='<f8')/256

def expected(depth,epoch,rev,y):
    validate(y)
    raw,w,b=load_head(depth)
    m=manifest(depth,rev)
    p,s,t=transform(m)
    v,c=compile_head(w,b,p,s,t)
    return dict(scope='A',epoch=epoch,depth=depth,transform=rev,base=sha(raw),
                map=sha(canonical(m).encode()),artifact=sha(v.astype('<f8').tobytes()+np.asarray([c],dtype='<f8').tobytes()),
                vector=sha(y.astype('<f8').tobytes())),w,b,p,s,t,v,c

def proposal(depth,epoch,rev,y):
    binding,w,b,p,s,t,v,c=expected(depth,epoch,rev,y)
    score=float(np.dot(v,y)+c)
    return dict(request='request-1',binding=binding,score=score,decision=release(score))

def check(p,identity,depth,epoch,rev,y):
    if digest(p)!=identity:return None
    binding,w,b,pos,s,t,_,_=expected(depth,epoch,rev,y)
    if p['binding']!=binding or p['request']!='request-1':return None
    x=float(np.dot(w,y[pos]*s+t)+b)
    score=p['score']
    if type(score) is not float or not np.isfinite(score) or abs(score-x)>1e-9*(1+abs(x)) or p['decision']!=release(x) or release(score)!=release(x):return None
    return Checked(canonical(p))

def publish_unfenced(db,checked):
    """Deliberately unsafe isolated comparator. Never part of runtime API."""
    p=json.loads(checked.payload);scope=p['binding']['scope']
    db.execute('BEGIN IMMEDIATE')
    try:
        receipt=canonical(dict(proposal=p,identity=digest(p)))
        old=db.execute('SELECT receipt FROM proposals WHERE scope=? AND request=?',(scope,p['request'])).fetchone()
        if old:
            db.rollback()
            return ('replay',json.loads(old[0])) if old[0]==receipt else ('conflict',None)
        db.execute('INSERT INTO proposals VALUES(?,?,?)',(scope,p['request'],receipt))
        db.commit()
        return 'first',json.loads(receipt)
    except BaseException:
        db.rollback()
        raise

def child(path,depth,h,fence):
    db=connect(path)
    epoch,d,rev=current(db,'A');assert d==depth
    y=vector(depth,h);p=proposal(depth,epoch,rev,y)
    checked=check(p,digest(p),depth,epoch,rev,y);assert checked
    print(canonical(p),flush=True)
    if sys.stdin.readline().strip()!='go':raise RuntimeError('handshake')
    result=publish(db,checked,crash=h if h in ('before','after') else None) if fence else publish_unfenced(db,checked)
    print(canonical(result),flush=True)
    db.close()

def controls(db,p,depth,h):
    y=vector(depth,h);alt=vector(depth,h,True)
    vals=dict(scope='B',epoch=3,depth=3-depth,transform=3,base='a'*64,map='b'*64,artifact='c'*64,vector='d'*64)
    checks={}
    for field,value in vals.items():
        bad=copy.deepcopy(p);bad['binding'][field]=value
        checks[field]=check(bad,digest(bad),depth,1,0,y) is None
    for field,value in [('score',p['score']+1),('decision',1-p['decision'] if p['decision'] is not None else 0)]:
        bad=copy.deepcopy(p);bad[field]=value
        checks[field]=check(bad,digest(bad),depth,1,0,y) is None
    q=proposal(depth,1,0,alt);checked=check(q,digest(q),depth,1,0,alt);assert checked
    checks['alternate']=publish(db,checked)[0]=='conflict'
    return checks

def history(root,depth,h,fence):
    path=str(root/f'{depth}-{h}-{fence}.db')
    db=connect(path);initialize(db,depth);db.close()
    proc=subprocess.Popen([sys.executable,'-m','tools.x567_compiled_publication','child',path,str(depth),h,str(int(fence))],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE,text=True)
    try:
        if not select.select([proc.stdout],[],[],15)[0]:raise TimeoutError('child ready')
        p=json.loads(proc.stdout.readline())
        db=connect(path)
        if h in ('same','changed','other'):
            assert advance(db,'B' if h=='other' else 'A',int(h!='same'),1)
        db.close()
        output,_=proc.communicate('go\n',timeout=15)
    finally:
        if proc.poll() is None:proc.kill();proc.wait()
    code=proc.returncode
    result=json.loads(output) if output else None
    db=connect(path)
    count_before=db.execute("SELECT count(*) FROM proposals").fetchone()[0]
    checked=check(p,digest(p),depth,1,0,vector(depth,h));assert checked
    fn=publish if fence else publish_unfenced
    retry=fn(db,checked)
    retry2=fn(db,checked)
    checks=controls(db,p,depth,h) if fence and h not in ('same','changed') else {}
    rows=[json.loads(x[0]) for x in db.execute("SELECT receipt FROM proposals ORDER BY scope,request")]
    record=dict(depth=depth,history=h,fence=fence,proposal=p,code=code,result=result,retry=retry,retry2=retry2,controls=checks,
                count_before=count_before,rows=rows,authority_a=current(db,'A'),authority_b=current(db,'B'))
    db.close()
    return record

def run(order,out):
    start=time.monotonic();cpu=time.process_time()
    cases=[(depth,h,fence) for depth in (1,2) for h in HIST for fence in (True,False) if fence or h not in ('before','after')]
    if order=='reverse':cases.reverse()
    with tempfile.TemporaryDirectory() as tmp:
        rows=[history(Path(tmp),*c) for c in cases]
    rows.sort(key=lambda r:(r['depth'],r['history'],r['fence']))
    Path(out).write_text(canonical(dict(rows=rows,wall=time.monotonic()-start,parent_cpu=time.process_time()-cpu,
                       child_cpu=resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime+resource.getrusage(resource.RUSAGE_CHILDREN).ru_stime,
                       child_rss=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss,numpy=np.__version__)))
if __name__=='__main__':
    if sys.argv[1]=='child':child(sys.argv[2],int(sys.argv[3]),sys.argv[4],bool(int(sys.argv[5])))
    else:run(sys.argv[1],sys.argv[2])
