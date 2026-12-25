"""X75 preregistered finite-horizon RL. Standard library only."""
import json, random, time, sys
from collections import Counter, defaultdict
from pathlib import Path

H=7
MIX={"A":(.85,.55),"B":(.60,.85)}
BUDGETS=(128,512,2048)
SEEDS=range(110,118)
METHODS=("safe","shortcut","oracle","offline_q","offline_model","online_q","sarsa","online_model")

def transitions(m,s,a):
    p=MIX[m][a]
    return ((min(5,s+1+a),p),(6 if a else s,1-p))

def step(m,s,a,rng):
    return transitions(m,s,a)[0 if rng.random()<MIX[m][a] else 1][0]

def plan(model):
    v=[0.0]*5+[1.,0.]
    actions=[]
    for _ in range(H):
        row=[]; new=[]
        for s in range(5):
            q=[sum(p*v[t] for t,p in model(s,a)) for a in range(2)]
            action=int(q[1]>q[0]+1e-12)
            row.append(action);new.append(q[action])
        actions.append(row);v=new+[1.,0.]
    return actions

def learn(m,seed,budget,method):
    rng=random.Random(seed)
    q=defaultdict(lambda:[0.,0.]); counts=defaultdict(Counter)
    pi=[[0]*5 for _ in range(H)]
    def estimate(s,a):
        c=counts[s,a];n=sum(c.values())
        return [(t,v/n) for t,v in c.items()] if n else [(6,1.)]
    def policy(h,s):
        if method.startswith("offline"): return rng.randrange(2)
        if rng.random()<.2:return rng.randrange(2)
        return pi[h-1][s] if method=="online_model" else int(q[h,s][1]>q[h,s][0]+1e-12)
    h=H;s=0;a=policy(h,s); completed=0; success=0; replans=0
    for i in range(budget):
        t=step(m,s,a,rng)
        done=t>=5 or h==1
        counts[s,a][t]+=1
        if method=="sarsa" and not done: nxt=policy(h-1,t)
        if method in ("offline_q","online_q","sarsa"):
            target=float(t==5)
            if not done:target+=q[h-1,t][nxt] if method=="sarsa" else max(q[h-1,t])
            q[h,s][a]+=.2*(target-q[h,s][a])
        if method=="online_model" and (i+1)%64==0:
            pi=plan(estimate); replans+=1
        if done:
            completed+=1;success+=int(t==5)
            h=H;s=0;a=policy(h,s)
        else:
            h-=1;s=t;a=nxt if method=="sarsa" else policy(h,s)
    if method=="offline_model":
        pi=plan(estimate);replans+=1
    elif method!="online_model":
        pi=[[int(q[h,s][1]>q[h,s][0]+1e-12) for s in range(5)] for h in range(1,H+1)]
    return pi,{"transitions":sum(sum(c.values()) for c in counts.values()),"completed":completed,"training_success":success,"replans":replans,"support":len(counts)}

def exact(m,pi):
    d=[1.,0.,0.,0.,0.,0.,0.]
    for h in range(H,0,-1):
        e=[0.]*7;e[5]=d[5];e[6]=d[6]
        for s in range(5):
            for t,p in transitions(m,s,pi[h-1][s]):e[t]+=d[s]*p
        d=e
    return d[5]

def simulated(m,pi,seed):
    rng=random.Random(10000+seed); win=0;steps=0
    for _ in range(256):
        s=0
        # Common random numbers: consume whole horizon even when terminal.
        for h in range(H,0,-1):
            u=rng.random()
            if s>=5:continue
            a=pi[h-1][s];steps+=1
            s=transitions(m,s,a)[0 if u<MIX[m][a] else 1][0]
        win+=int(s==5)
    return win,steps

def main(out):
    rows=[]; timing=Counter()
    for m in MIX:
        for b in BUDGETS:
            for seed in SEEDS:
                for method in METHODS:
                    start=time.process_time()
                    if method=="oracle":pi=plan(lambda s,a:transitions(m,s,a))
                    elif method in ("safe","shortcut"): pi=[[int(method=="shortcut")]*5 for _ in range(H)]
                    else:pi,train=learn(m,seed,b,method)
                    if method in METHODS[:3]:train=dict(transitions=0,completed=0,training_success=0,replans=0,support=0)
                    timing[method]+=time.process_time()-start
                    win,steps=simulated(m,pi,seed)
                    rows.append(dict(mix=m,budget=b,seed=seed,method=method,policy=pi,train=train,exact=exact(m,pi),wins=win,eval_steps=steps))
    Path(out).write_text(json.dumps(rows,separators=(",",":"))+"\n")
    print(json.dumps(dict(training_process_seconds=timing)))
if __name__=="__main__":main(sys.argv[1])
