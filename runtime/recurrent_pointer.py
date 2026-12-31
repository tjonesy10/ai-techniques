"""Fixed numeric JSON Pointer transducer; source-addressed patch subset."""
import copy,hashlib,json,re
import numpy as np

def canonical(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
class Bad(ValueError):
    pass
# Classes / ~ 0 1 other; states initial, token, escape, invalid.
# Emissions none,new field,literal,slash,tilde.
TABLE=(
    ((1,1),(3,0),(3,0),(3,0),(3,0)),
    ((1,1),(2,0),(1,2),(1,2),(1,2)),
    ((3,0),(3,0),(1,4),(1,3),(3,0)),
    ((3,0),(3,0),(3,0),(3,0),(3,0)),
)
def compile_bank(dtype):
    bank=np.zeros((5,9,4),dtype=dtype)
    for state,row in enumerate(TABLE):
        for c,(n,e) in enumerate(row):
            bank[c,n,state]=1;bank[c,4+e,state]=1
    bank.flags.writeable=False
    return bank
def decode_recurrent(path,bank):
    s=np.zeros(4,bank.dtype);s[0]=1
    tokens=[]
    for c in path:
        cls={'/':0,'~':1,'0':2,'1':3}.get(c,4)
        output=bank[cls]@s
        s=output[:4];e=int(output[4:].argmax())
        if e==1:tokens.append('')
        elif e==2:tokens[-1]+=c
        elif e==3:tokens[-1]+='/'
        elif e==4:tokens[-1]+='~'
    if int(s.argmax()) in (2,3):raise Bad('pointer')
    return tokens
def decode_direct(path):
    if path=='':return []
    if not path.startswith('/'):raise Bad('pointer')
    parts=path[1:].split('/')
    if any(re.search(r'~(?:[^01]|$)',t) for t in parts):raise Bad('pointer')
    return [t.replace('~1','/').replace('~0','~') for t in parts]
def get_slot(container,key):
    if isinstance(container,dict):
        if key not in container:raise Bad('missing')
        return key
    if isinstance(container,list):
        if not re.fullmatch(r'(?:0|[1-9][0-9]*)',key):raise Bad('index')
        ix=int(key)
        if ix>=len(container):raise Bad('index')
        return ix
    raise Bad('noncontainer')
def resolve(doc,tokens):
    parent=None;slot=None;value=doc
    for k in tokens:
        parent=value;slot=get_slot(parent,k);value=parent[slot]
    return parent,slot,value
def equal(a,b):
    if isinstance(a,bool) or isinstance(b,bool):return type(a)==type(b) and a==b
    if isinstance(a,(int,float)) and isinstance(b,(int,float)):return a==b
    if type(a)!=type(b):return False
    if isinstance(a,dict):return a.keys()==b.keys() and all(equal(a[k],b[k]) for k in a)
    if isinstance(a,list):return len(a)==len(b) and all(equal(x,y) for x,y in zip(a,b))
    return a==b
def observation(doc,index,path,tokens,value):
    p=dict(doc=digest(doc),index=index,path=path,tokens=tokens,target=digest(value))
    return dict(body=p,sha=digest(p))
def check_observation(obs,doc,index,path):
    try:
        tokens=decode_direct(path);_,_,value=resolve(doc,tokens)
    except Bad:return False
    return obs==observation(doc,index,path,tokens,value)
def run(doc,patch,decoder,controls=False):
    current=copy.deepcopy(doc);events=[];checks=[]
    for index,op in enumerate(patch):
        path=op['path'];tokens=None
        try:
            tokens=decoder(path);parent,slot,v=resolve(current,tokens)
        except Bad:
            events.append(dict(index=index,before=digest(current),tokens=None if tokens is None else digest(tokens),obs=None,after=None))
            return dict(ok=False,result=None,events=events,controls=checks)
        obs=observation(current,index,path,tokens,v)
        if not check_observation(obs,current,index,path):raise AssertionError('observation incorrect')
        if controls:
            for field,wrong in [('doc','0'*64),('index',index+1),('path',path+'!'),('target','0'*64),('tokens',tokens+['!'])]:
                body=copy.deepcopy(obs['body']);body[field]=wrong
                altered=dict(body=body,sha=digest(body))
                checks.append([index,field,not check_observation(altered,current,index,path)])
        before=digest(current)
        kind=op['op']
        if kind=='test':
            if not equal(v,op['value']):
                events.append(dict(index=index,before=before,tokens=digest(tokens),obs=obs['sha'],after=None))
                return dict(ok=False,result=None,events=events,controls=checks)
        elif kind=='replace':
            if parent is None:current=copy.deepcopy(op['value'])
            else:parent[slot]=copy.deepcopy(op['value'])
        elif kind=='remove':
            if parent is None:raise AssertionError('root remove outside scope')
            del parent[slot]
        else:raise AssertionError('outside scope')
        after=digest(current)
        if controls:
            checks.append([index,'next-index',not check_observation(obs,current,index+1,path)])
            if before!=after:checks.append([index,'stale',not check_observation(obs,current,index,path)])
        events.append(dict(index=index,before=before,tokens=digest(tokens),obs=obs['sha'],after=after))
    return dict(ok=True,result=digest(current),events=events,controls=checks)
