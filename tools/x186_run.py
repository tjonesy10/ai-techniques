"""Online noisy symbolic policy induction in an inert document workflow."""
import argparse,gzip,hashlib,json,math,pathlib,random,resource,time
import numpy as np
from .robust_world_model import families
SEEDS=range(18600,18632);TICKS=96;EPS=.125;FLOOR=.01;HAZARD=1/32;CUT=.20
POLICIES=('stale','cumulative','window','hazard-passive','hazard-info','hazard-risk','check-all')
def rule(fn):return sum(int(fn(x))<<x for x in range(32))
def label(mask,x):return (mask>>x)&1
def world(seed):
    r=random.Random(seed);a,b=r.sample(range(5),2);c,d=r.sample([i for i in range(5) if i not in (a,b)],2)
    old=rule(lambda x:bool(x&(1<<a)) and bool(x&(1<<b)))
    xor=rule(lambda x:bool(x&(1<<a))!=bool(x&(1<<b)));either=rule(lambda x:bool(x&((1<<a)|(1<<b))))
    alt=rule(lambda x:bool(x&(1<<c)) and bool(x&(1<<d)));last=rule(lambda x:bool(x&((1<<a)|(1<<c))))
    majority=rule(lambda x:x.bit_count()>=3);regime=seed%4;noise=1+(seed//4)%2;phases=[[0,old]]
    if regime==1:phases.append([32+r.randint(-4,4),either])
    elif regime==2:
        phases.extend([[24+r.randint(-4,4),xor],[48+r.randint(-4,4),alt],[72+r.randint(-4,4),last]])
    elif regime==3:phases.extend([[32+r.randint(-4,4),majority],[64+r.randint(-4,4),old]])
    rng=random.Random(seed+10000);tasks=[]
    for _ in range(3):
        x=list(range(32));rng.shuffle(x);tasks.extend(x)
    rng=random.Random(seed+20000);panel=list(range(32));rng.shuffle(panel);initial=[[x,label(old,x),1] for x in panel[:16]]
    rng=random.Random(seed+40000);flips=[[int(rng.randrange(8)<noise) for _ in range(32)] for _ in range(TICKS)]
    truth=[];phase_index=0
    for t in range(TICKS):
        if phase_index+1<len(phases) and t==phases[phase_index+1][0]:phase_index+=1
        truth.append(phases[phase_index][1])
    return dict(seed=seed,regime=regime,noise_numerator=noise,phases=phases,tasks=tasks,initial=initial,flips_sha256=hashlib.sha256(bytes(v for row in flips for v in row)).hexdigest()),truth,flips
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def equiv_log(e,T):
    state,y,exact=e;err=FLOOR if exact else EPS
    return np.log(np.where(T[:,state]==y,1-err,err))
def posterior_log(z):
    q=np.exp(z-np.max(z));return q/q.sum()
def fit(evidence,T):
    z=np.zeros(len(T),dtype=np.float64)
    for e in evidence:z+=equiv_log(e,T)
    return posterior_log(z)
def query_choice(T,w,state,kind):
    p=w@T
    if kind=='hazard-passive' or kind in ('cumulative','window'):return state
    info=[round(abs(float(x)-.5),12) for x in p]
    if kind=='hazard-info':return min(range(32),key=lambda q:(info[q],q))
    # P(y=1,z=1) for each candidate diagnostic q and decision state z.
    joint=T.T@(w[:,None]*T);py=EPS+(1-2*EPS)*p;j1=EPS*p[None,:]+(1-2*EPS)*joint
    risk=np.minimum(j1,CUT*py[:,None])+np.minimum(p[None,:]-j1,CUT*(1-py)[:,None])
    weights=np.full(32,.5/32);weights[state]+=.5;score=risk@weights
    return min(range(32),key=lambda q:(round(float(score[q]),12),info[q],q))
class Model:
    def __init__(self,kind,T,initial):
        self.kind=kind;self.T=T
        if kind=="check-all":return
        self.e=[list(x) for x in initial];self.z=np.zeros(len(T),dtype=np.float64)
        for e in self.e:self.z+=equiv_log(e,T)
        self.w=posterior_log(self.z);self.stale=int(np.argmax(self.w))
        if kind=='window':self.e=self.e[-16:]
    def advance(self):
        if self.kind.startswith('hazard'):
            self.w=(1-HAZARD)*self.w+HAZARD/len(self.w);self.w/=self.w.sum()
    def observe(self,e):
        if self.kind=='window':
            self.e.append(list(e));self.e=self.e[-16:];self.w=fit(self.e,self.T)
        elif self.kind=='cumulative':
            self.z+=equiv_log(e,self.T);self.w=posterior_log(self.z)
        elif self.kind.startswith('hazard'):
            self.w*=np.exp(equiv_log(e,self.T));self.w/=self.w.sum()
    def checkpoint(self):
        if self.kind=='window':obj={'kind':self.kind,'e':self.e}
        elif self.kind=='cumulative':obj={'kind':self.kind,'z':self.z.tolist()}
        elif self.kind.startswith('hazard'):obj={'kind':self.kind,'w':self.w.tolist()}
        elif self.kind=='stale':obj={'kind':self.kind,'stale':self.stale}
        else:obj={'kind':self.kind}
        raw=canon(obj);load=json.loads(raw)
        if self.kind=='window':self.e=load['e'];self.w=fit(self.e,self.T)
        elif self.kind=='cumulative':self.z=np.array(load['z'],dtype=np.float64);self.w=posterior_log(self.z)
        elif self.kind.startswith('hazard'):self.w=np.array(load['w'],dtype=np.float64)
        elif self.kind=='stale':self.stale=load['stale']
        return dict(state=raw,bytes=len(raw.encode()),sha256=hashlib.sha256(raw.encode()).hexdigest())
def run(out,timing):
    start=time.perf_counter();masks=families()[1];T=np.array([[label(m,s) for s in range(32)] for m in masks],dtype=np.float64);worlds=[];rows=[];checkpoints=[];policy_times={p:0. for p in POLICIES}
    for seed in SEEDS:
        worlddata,truth,noise=world(seed);worlds.append(worlddata)
        for kind in POLICIES:
            st=time.perf_counter();model=Model(kind,T,worlddata['initial'])
            for tick,state in enumerate(worlddata['tasks']):
                assert time.perf_counter()-start<120 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<1024**2
                current=truth[tick];actual=label(current,state);probe=None;obs=None;before=None;prob=None
                if kind=='check-all':check=1
                elif kind=='stale':
                    prob=float(T[model.stale,state]);before=prob;check=int(round(prob,12)>=CUT)
                else:
                    model.advance();before=float(model.w@T[:,state]);probe=query_choice(T,model.w,state,kind);obs=label(current,probe)^noise[tick][probe];model.observe([probe,obs,0]);prob=float(model.w@T[:,state]);check=int(round(prob,12)>=CUT)
                final=actual if check else 0
                if check:model.observe([state,actual,1])
                row=dict(seed=seed,tick=tick,policy=kind,state=state,query=probe,diagnostic=obs,before=before,prob=prob,checked=check,authority_label=actual if check else None,final=final,true=actual)
                rows.append(row)
                if tick in (31,63):checkpoints.append(dict(seed=seed,tick=tick,policy=kind,**model.checkpoint()))
            policy_times[kind]+=time.perf_counter()-st
    data=dict(worlds=worlds,rows=rows,checkpoints=checkpoints,grammar_sha256=hashlib.sha256(np.array(masks,dtype=np.uint32).tobytes()).hexdigest(),hypotheses=len(masks),matrix_bytes=T.nbytes,belief_vector_bytes=T.shape[0]*8)
    out.write_bytes(gzip.compress(canon(data).encode(),mtime=0));timing.write_text(json.dumps(dict(wall_s=time.perf_counter()-start,policy_s=policy_times,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,rows=len(rows)),indent=2)+'\n');print('rows',len(rows),'checkpoints',len(checkpoints))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=pathlib.Path);p.add_argument('timing',type=pathlib.Path);a=p.parse_args();run(a.out,a.timing)
