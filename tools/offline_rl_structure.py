"""X76 frozen offline RL ablations, standard library."""
import json,random,hashlib,sys,time
from collections import Counter,defaultdict
from pathlib import Path

MIX=("S","V")
LOGS=("random","biased")
SEEDS=range(210,218)
BUDGETS=(128,512,2048)
METHODS=("safe","shortcut","oracle","pooled","phase","indexed","indexed3","batch_q","q1","q8")
def prob(m,h,a):
    return ((.8,.65) if m=="S" else (.85,.3) if h>=4 else (.3,.95))[a]
def nxt(s,a,u,p):
    return min(5,s+1+a) if u<p else 6 if a else s
def log(m,b,seed,n):
    rng=random.Random(seed);s=0;h=7;ls=[]
    for _ in range(n):
        a=int(rng.random()<(.5 if b=="random" else .05))
        t=nxt(s,a,rng.random(),prob(m,h,a))
        ls.append([h,s,a,t])
        if t>=5 or h==1:s=0;h=7
        else:s=t;h-=1
    return ls

def digest(ls):return hashlib.sha256(json.dumps(ls,separators=(",",":")).encode()).hexdigest()
def key(k,h,s,a):
    return (0 if k=="pooled" else int(h>=4) if k=="phase" else h,s,a)
def fit(m,k,ls):
    reads=0;backups=0
    pi=[]
    if k in ("safe","shortcut"):return [[int(k=="shortcut")]*5 for _ in range(7)],reads,backups
    if k in ("q1","q8"):
        q=defaultdict(lambda:[0.,0.])
        for _ in range(int(k[1:])):
            for h,s,a,t in ls:
                target=float(t==5)+(max(q[h-1,t]) if h>1 and t<5 else 0.)
                q[h,s][a]+=.2*(target-q[h,s][a]);reads+=1
        return [[int(q[h,s][1]>q[h,s][0]+1e-12) for s in range(5)] for h in range(1,8)],reads,backups
    counts=defaultdict(Counter); buckets=defaultdict(list)
    if k=="batch_q":
        for h,s,a,t in ls:buckets[h,s,a].append(t);reads+=1
    elif k!="oracle":
        for h,s,a,t in ls:counts[key(k,h,s,a)][t]+=1;reads+=1
    v=[0.]*5+[1.,0.]
    for h in range(1,8):
        row=[];new=[]
        for s in range(5):
            vals=[]
            for a in (0,1):
                if k=="oracle":
                    p=prob(m,h,a);val=p*v[min(5,s+1+a)]+(1-p)*v[6 if a else s]
                elif k=="batch_q":
                    ts=buckets[h,s,a];reads+=len(ts);val=sum(v[t] for t in ts)/len(ts) if ts else 0.
                else:
                    c=counts[key(k,h,s,a)];n=sum(c.values())
                    val=sum(n_t*v[t] for t,n_t in c.items())/n if n>=(3 if k=="indexed3" else 1) else 0.
                vals.append(val);backups+=1
            a=int(vals[1]>vals[0]+1e-12);row.append(a);new.append(vals[a])
        pi.append(row);v=new+[1.,0.]
    return pi,reads,backups

def exact(m,pi):
    d=[1.,0.,0.,0.,0.,0.,0.]
    for h in range(7,0,-1):
        e=[0.]*7;e[5]=d[5];e[6]=d[6]
        for s in range(5):
            a=pi[h-1][s];p=prob(m,h,a)
            e[min(5,s+1+a)]+=p*d[s];e[6 if a else s]+=(1-p)*d[s]
        d=e
    return d[5]
def simulate(m,pi,seed,support):
    rng=random.Random(20000+seed);wins=steps=unsupported=0
    for _ in range(128):
        s=0;bad=False
        for h in range(7,0,-1):
            u=rng.random()
            if s>=5:continue
            a=pi[h-1][s];steps+=1;bad|=(h,s,a) not in support
            s=nxt(s,a,u,prob(m,h,a))
        wins+=s==5;unsupported+=bad
    return wins,steps,unsupported

def main(out):
    rows=[];times=Counter();log_time=0.
    for m in MIX:
      for b in LOGS:
       for n in BUDGETS:
        for se in SEEDS:
            start=time.process_time();ls=log(m,b,se,n);dg=digest(ls)
            support={(h,s,a) for h,s,a,t in ls};log_time+=time.process_time()-start
            for k in METHODS:
                start=time.process_time();pi,reads,backups=fit(m,k,ls);times[k]+=time.process_time()-start
                w,steps,unsupported=simulate(m,pi,se,support)
                rows.append(dict(mix=m,logging=b,budget=n,seed=se,method=k,log_sha=dg,log_support=len(support),log_shortcuts=sum(a for h,s,a,t in ls),pi=pi,sample_reads=reads,backups=backups,exact=exact(m,pi),wins=w,steps=steps,unsupported_episodes=unsupported))
    Path(out).write_text(json.dumps(rows,separators=(",",":"))+"\n")
    print(json.dumps(dict(log_process_seconds=log_time,fit_process_seconds=times)))
if __name__=="__main__":main(sys.argv[1])
