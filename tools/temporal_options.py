"""X90: matched primitive-budget tabular SMDP learning; stdlib only."""
import json, random, sys, time
from collections import defaultdict
BUDGETS=(1024,4096,16384,32768)
ARMS=("primitive","fixed","interrupt")
TASKS=("stable","changing")
STATES=[(x,g,t) for t in range(14) for x in range(9) for g in (0,8)]
def move(s,a,flip,arm,cap=3):
    x,g,t=s
    initial=g
    d=(-1,1)[a%2]
    total=stale=checks=0
    done=False
    for k in range(min(1 if a<2 else 3,cap)):
        if g!=initial and (g-x)*d<0: stale+=1
        x=max(0,min(8,x+d)); t+=1
        if t==2 and flip: g=8-g
        done=x==g or t==14
        total-=1+15*(t==14 and x!=g)
        if done: break
        if a>=2 and arm=="interrupt":
            checks+=1
            if g!=initial: break
    return (x,g,t),total,k+1,done,stale,checks
def assess(policy,task,arm):
    result=[]
    for x in range(2,7):
        for g in (0,8):
            for f in range(2 if task=="changing" else 1):
                s=(x,g,0); r=dec=st=checks=0; done=False
                while not done:
                    a=policy[STATES.index(s)]
                    s,v,n,done,w,c=move(s,a,f,arm)
                    r+=v;dec+=1;st+=w;checks+=c
                result.append([x,g,f,r,s[0]==s[1],s[2],dec,st,checks])
    return result
def main():
    out=[]
    for task in TASKS:
        for arm in ARMS:
            for seed in range(900,908):
                reset=random.Random(seed); act=random.Random(10_000+seed)
                n_actions=2 if arm=="primitive" else 4
                q=defaultdict(lambda:[0.0]*n_actions)
                steps=updates=checks=episodes=truncated=0
                def start():
                    return (reset.randrange(2,7),8*reset.randrange(2),0),reset.randrange(2) if task=="changing" else 0
                for budget in BUDGETS:
                    s,f=start()
                    while steps<budget:
                        a=act.randrange(n_actions) if act.random()<.2 else max(range(n_actions),key=q[s].__getitem__)
                        ns,r,n,done,_,c=move(s,a,f,arm,budget-steps)
                        q[s][a]+=.2*(r+(0 if done else max(q[ns]))-q[s][a])
                        steps+=n;updates+=1;checks+=c
                        if done: episodes+=1
                        if steps==budget:
                            truncated+=not done
                        elif done: ns,f=start()
                        s=ns
                    policy=[max(range(n_actions),key=q[s].__getitem__) for s in STATES]
                    out.append(dict(task=task,arm=arm,seed=seed,budget=budget,updates=updates,checks=checks,episodes=episodes,truncated=truncated,policy=policy,outcomes=assess(policy,task,arm)))
    json.dump(out,sys.stdout,separators=(",",":"))
if __name__=="__main__": main()
