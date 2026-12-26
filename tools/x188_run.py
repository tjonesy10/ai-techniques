"""Candidate: predictive-surprise-triggered symbolic hypothesis expansion."""
import argparse,gzip,hashlib,itertools,json,pathlib,random,resource,time
import numpy as np
from .robust_world_model import families
from .x186_run import rule,label,canon,fit
SEEDS=range(18800,18864);POLICIES=('narrow','expanded','adaptive','scheduled','check-all');CUT=.2
def grammar():
    narrow=list(families()[1]);new=set()
    for signs in itertools.product((-1,0,1),repeat=5):
        new.add(rule(lambda x:all(s==0 or bool(x&(1<<i))==(s==1) for i,s in enumerate(signs))))
    for n in range(3,6):
        for bits in itertools.combinations(range(5),n):
            for k in range(2,n):new.add(rule(lambda x:sum(bool(x&(1<<i)) for i in bits)>=k))
    return narrow+sorted(new-set(narrow)),len(narrow)
def world(seed):
    r=random.Random(seed);a,b=r.sample(range(5),2);c,d=r.sample([i for i in range(5) if i not in (a,b)],2)
    on=lambda x,i:bool(x&(1<<i))
    old=rule(lambda x:on(x,a) and on(x,b));either=rule(lambda x:on(x,a) or on(x,b));xor=rule(lambda x:on(x,a)!=on(x,b))
    alt=rule(lambda x:on(x,c) and on(x,d));last=rule(lambda x:on(x,a) or on(x,c));majority=rule(lambda x:x.bit_count()>=3)
    signed=rule(lambda x:on(x,a) and not on(x,b));signed_alt=rule(lambda x:not on(x,a) and on(x,c));neg=rule(lambda x:not on(x,a))
    subset=rule(lambda x:sum(on(x,i) for i in (a,b,c))>=2);signed_cd=rule(lambda x:on(x,c) and not on(x,d));parity=rule(lambda x:sum(on(x,i) for i in (a,b,c))%2)
    regime=seed%8;noise=1+(seed//8)%2;phases=[[0,old]]
    cases={0:[],1:[(32,either)],2:[(24,xor),(48,alt),(72,last)],3:[(32,majority),(64,old)],4:[(32,signed),(64,signed_alt)],5:[(32,neg),(64,old)],6:[(32,subset),(64,signed_cd)],7:[(32,parity),(64,old)]}
    phases += [[t+r.randint(-4,4),m] for t,m in cases[regime]]
    rng=random.Random(seed+10000);tasks=[]
    for _ in range(3):
        x=list(range(32));rng.shuffle(x);tasks.extend(x)
    rng=random.Random(seed+20000);panel=list(range(32));rng.shuffle(panel);initial=[[x,label(old,x),1] for x in panel[:16]]
    rng=random.Random(seed+40000);flips=[[int(rng.randrange(8)<noise) for _ in range(32)] for _ in range(96)]
    truth=[next(m for t,m in reversed(phases) if t<=j) for j in range(96)]
    return dict(seed=seed,regime=regime,noise_numerator=noise,phases=phases,tasks=tasks,initial=initial,flips_sha256=hashlib.sha256(bytes(v for row in flips for v in row)).hexdigest()),truth,flips
def change(w,total):return np.concatenate((w*.75,np.full(total-len(w),.25/(total-len(w)))))
def update(w,col,y,err):
    w=w*np.where(col==y,1-err,err);return w/w.sum()
def run(out,timing):
    start=time.perf_counter();masks,narrow=grammar();T=np.array([[label(m,s) for s in range(32)] for m in masks],dtype=np.float64);N=len(T);worlds=[];rows=[];checkpoints=[];policy_times={p:0. for p in POLICIES}
    for seed in SEEDS:
        wd,truth,noise=world(seed);worlds.append(wd)
        for kind in POLICIES:
            st=time.perf_counter();size=N if kind=='expanded' else narrow;w=fit(wd['initial'],T[:size]);flags=[];expanded_at=None
            for tick,state in enumerate(wd['tasks']):
                assert time.perf_counter()-start<120 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<1024**2
                actual=label(truth[tick],state);before=prob=obs=None;active=0;surprise=None;trigger=False
                if kind=='check-all':check=1
                else:
                    if kind=='scheduled' and tick==32:
                        w=change(w,N);size=N;expanded_at=tick;trigger=True
                    active=size;w=(31/32)*w+1/(32*size);w/=w.sum();col=T[:size,state]
                    before=float(w@col);obs=actual^noise[tick][state];w=update(w,col,obs,.125);prob=float(w@col);check=int(round(prob,12)>=CUT)
                    if check:
                        surprise=int(round(prob if actual else 1-prob,12)<.15);flags=(flags+[surprise])[-8:]
                        w=update(w,col,actual,.01)
                        if kind=='adaptive' and size==narrow and sum(flags)>=2:
                            w=change(w,N);size=N;expanded_at=tick;trigger=True
                rows.append(dict(seed=seed,tick=tick,policy=kind,state=state,active=active,before=before,prob=prob,diagnostic=obs,checked=check,authority_label=actual if check else None,final=actual if check else 0,true=actual,surprise=surprise,trigger=trigger))
                if tick in (31,63):
                    obj=dict(kind=kind,w=w.tolist(),flags=flags,expanded_at=expanded_at) if kind!='check-all' else dict(kind=kind);raw=canon(obj);saved=json.loads(raw)
                    if kind!='check-all':w=np.array(saved['w']);flags=saved['flags'];expanded_at=saved['expanded_at']
                    checkpoints.append(dict(seed=seed,tick=tick,policy=kind,state=raw,bytes=len(raw.encode()),sha256=hashlib.sha256(raw.encode()).hexdigest()))
            policy_times[kind]+=time.perf_counter()-st
    data=dict(worlds=worlds,rows=rows,checkpoints=checkpoints,narrow=narrow,expanded=N,grammar_sha256=hashlib.sha256(np.array(masks,dtype=np.uint32).tobytes()).hexdigest())
    out.write_bytes(gzip.compress(canon(data).encode(),mtime=0));timing.write_text(json.dumps(dict(wall_s=time.perf_counter()-start,policy_s=policy_times,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,rows=len(rows)),indent=2)+'\n');print('rows',len(rows),'checkpoints',len(checkpoints),'hypotheses',narrow,N)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=pathlib.Path);p.add_argument('timing',type=pathlib.Path);a=p.parse_args();run(a.out,a.timing)
