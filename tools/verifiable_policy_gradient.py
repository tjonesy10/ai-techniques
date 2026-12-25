"""X82: small sequential policy learning with exact terminal reward."""
import random,itertools,math,sys,time,json,hashlib,gzip,base64
from pathlib import Path
import numpy as np
OPS=tuple(itertools.product(range(3),repeat=4))
MIX=("U","M");SEEDS=range(830,834);METHODS=("supervised","reinforce","critic")
def digest(x):return hashlib.sha256(json.dumps(x,separators=(",",":"),sort_keys=True).encode()).hexdigest()
def apply(v,n,a):return np.where(a==0,v+n,np.where(a==1,v-n,v*n))
def val(ns,ops):
    v=ns[0]
    for n,a in zip(ns[1:],ops):v=v+n if a==0 else v-n if a==1 else v*n
    return v
def tasks(m,count):
    rng=random.Random(821 if m=="U" else 822);seen=set();out=[]
    while len(out)<count:
        ns=tuple(rng.randint(1,9) for _ in range(5))
        if ns in seen:continue
        seen.add(ns);ops=rng.choices(range(3),weights=(1,1,1) if m=="U" else (2,2,6),k=4)
        out.append([*ns,val(ns,ops)])
    return out
def feat(task,acc,step):
    t=task[:,5];sl=lambda z:np.sign(z)*np.log1p(np.abs(z))/10
    n=len(task);stepcol=np.zeros((n,4));stepcol[:,step]=1
    return np.column_stack((task[:,:5]/9,sl(acc),sl(t),sl(t-acc),acc/59049,t/59049,stepcol,np.ones(n)))
def init(seed):
    r=np.random.default_rng(seed)
    return r.normal(0,.15,(15,24)),r.normal(0,.15,(24,3))
def forward(x,w,z):
    h=np.tanh(x@w);logit=h@z;v=np.exp(logit-logit.max(axis=1,keepdims=True));p=v/v.sum(axis=1,keepdims=True)
    return h,p
def grads(x,h,p,a,adv,w,z):
    d=p.copy();d[np.arange(len(a)),a]-=1;d*=adv[:,None]/len(a)
    return x.T@((d@z.T)*(1-h*h)),h.T@d
def fit(m,method,seed,ts):
    rng=np.random.default_rng(seed+9000);w,z=init(seed);critic=np.zeros(15)
    arr=np.array(ts,dtype=np.int64);teacher=[];teacher_checks=0
    if method=="supervised":
        for t in ts:
            for a in OPS:
                teacher_checks+=1
                if val(t[:5],a)==t[5]:teacher.append(a);break
        teacher=np.array(teacher)
    successes=0;history=[];episodes=0
    for epoch in range(32):
        epoch_success=0
        for ids in np.array_split(rng.permutation(len(ts)),8):
            task=arr[ids];acc=task[:,0].copy();trace=[]
            for k in range(4):
                x=feat(task,acc,k);h,p=forward(x,w,z)
                a=teacher[ids,k] if method=="supervised" else np.minimum((rng.random(len(ids))[:,None]>np.cumsum(p,axis=1)).sum(axis=1),2)
                trace.append((x,h,p,a));acc=apply(acc,task[:,k+1],a)
            rew=(acc==task[:,5]).astype(float);epoch_success+=int(rew.sum());episodes+=len(ids)
            dw=np.zeros_like(w);dz=np.zeros_like(z);dc=np.zeros_like(critic)
            for x,h,p,a in trace:
                if method=="critic":
                    v=1/(1+np.exp(-np.clip(x@critic,-40,40)));adv=rew-v;dc+=x.T@((v-rew)*v*(1-v))/len(ids)
                else:adv=np.ones(len(ids)) if method=="supervised" else rew
                g1,g2=grads(x,h,p,a,adv,w,z);dw+=g1;dz+=g2
            w-=.08*dw/4;z-=.08*dz/4;critic-=.1*dc/4
        successes+=epoch_success;history.append(epoch_success)
    return dict(w=w.tolist(),z=z.tolist(),critic=critic.tolist(),episodes=episodes,actions=4*episodes,successes=successes,history=history,teacher_checks=teacher_checks)
def encode(o,path):
    Path(path).write_bytes(base64.b64encode(gzip.compress(json.dumps(o,separators=(",",":"),sort_keys=True).encode(),mtime=0))+b"\n")
def decode(path):return json.loads(gzip.decompress(base64.b64decode(Path(path).read_bytes())))
def fit_phase(out):
    models={};times={}
    for m in MIX:
        ts=tasks(m,512);models[m]={"training_sha":digest(ts),"models":{}}
        for method in METHODS:
            for seed in SEEDS:
                st=time.process_time();models[m]["models"][f"{method}:{seed}"]=fit(m,method,seed,ts);times[f"{m}:{method}:{seed}"]=time.process_time()-st
    encode(models,out);print(json.dumps(times))
def beam(t,w,z,k):
    cur=[(0.,(),t[0])];calls=0
    for step in range(4):
        a=np.array([v[2] for v in cur]);task=np.repeat(np.array(t)[None,:],len(a),axis=0)
        _,p=forward(feat(task,a,step),w,z);calls+=len(cur);nxt=[]
        for j,(lp,path,v) in enumerate(cur):
            for op in range(3):
                nv=int(apply(v,t[step+1],op));nxt.append((lp+math.log(float(p[j,op])),path+(op,),nv))
        cur=sorted(nxt,key=lambda x:(-x[0],x[1]))[:k]
    return [v[1] for v in cur],calls
def score(t,paths,calls):
    used=0;witness=None
    for a in paths:
        used+=1
        if val(t[:5],a)==t[5]:witness=list(a);break
    return [witness,used,calls,digest([list(a) for a in paths])]
def evaluate(frozen,out):
    rows=[]
    for m in MIX:
        all_t=tasks(m,640);assert digest(all_t[:512])==frozen[m]["training_sha"]
        for i,t in enumerate(all_t[512:]):
            for k in (1,4,8):
                seq=random.Random(82000+i).sample(list(OPS),k)
                for method,paths in (("lex",OPS[:k]),("random",seq)):
                    rows.append([m,i,method,0,k,*score(t,paths,0)])
                for name,model in frozen[m]["models"].items():
                    method,seed=name.split(":");paths,calls=beam(t,np.array(model["w"]),np.array(model["z"]),k)
                    rows.append([m,i,method,int(seed),k,*score(t,paths,calls)])
            rows.append([m,i,"exact",0,81,*score(t,OPS,0)])
    encode(rows,out)
if __name__=="__main__":
    if sys.argv[1]=="fit":fit_phase(sys.argv[2])
    else:evaluate(decode(sys.argv[2]),sys.argv[3])
