"""Matched-budget constrained contextual-bandit comparison X91."""
import random,json,sys
from collections import deque
MIXES=("uniform","concentrated")
ARMS=("reward","penalty","global","context","shield")
BUDGETS=(1024,4096,16384,32768)
def probabilities(m,i):
    return (55+i%3,78+i%4,94+i%3), ((0,3+i%3,12+i%4) if m=="uniform" else ((0,3+i%3,6+i%4) if i<6 else (0,20,40)))
def fit(m,arm,seed):
    env=random.Random(seed); chooser=random.Random(seed+10000)
    cells=[[[0,0,0] for _ in range(3)] for _ in range(8)]
    dual=0.; local=[0.]*8
    reward=defect=forbidden=0
    byctx=[[0,0,0,0] for _ in range(8)]
    recent=deque(maxlen=16)
    def allowed(i):
        return [a for a in range(3) if arm!="shield" or probabilities(m,i)[1][a]<=10]
    def greedy(i):
        lam=1.5 if arm=="penalty" else dual+local[i]
        def score(a):
            n,r,c=cells[i][a]
            return r/n-lam*c/n if n else 1.
        return max(allowed(i),key=score)
    for step in range(1,32769):
        i=env.randrange(8); rolls=[env.randrange(100) for _ in range(6)]
        r,c=probabilities(m,i)
        a=chooser.choice(allowed(i)) if chooser.random()<.15 else greedy(i)
        rt,ct=int(rolls[2*a]<r[a]),int(rolls[2*a+1]<c[a])
        v=cells[i][a];v[0]+=1;v[1]+=rt;v[2]+=ct
        reward+=rt;defect+=ct;forbidden+=c[a]>10
        b=byctx[i];b[0]+=1;b[1]+=rt;b[2]+=ct;b[3]+=c[a]>10
        if arm in ("global","context"):dual=max(0.,dual+.02*(ct-.08))
        if arm=="context":local[i]=max(0.,local[i]+.05*(ct-.10))
        if step%256==0: recent.append([greedy(j) for j in range(8)])
        if step in BUDGETS:
            ps=list(recent)
            ctx=[]
            for j in range(8):
                wr,wc=probabilities(m,j)
                rr=sum(wr[p[j]] for p in ps);cc=sum(wc[p[j]] for p in ps)
                accepted=sum(wr[p[j]]*(100-wc[p[j]]) for p in ps)
                ff=sum(wc[p[j]]>10 for p in ps)
                ctx.append([rr,cc,accepted,ff])
            yield dict(mix=m,arm=arm,seed=seed,budget=step,snapshots=ps,ctx=ctx,train=[reward,defect,forbidden],byctx=[z[:] for z in byctx],counts=[[z[:] for z in x] for x in cells],dual=dual,local=local[:])
if __name__=="__main__":
    json.dump([r for m in MIXES for a in ARMS for s in range(910,918) for r in fit(m,a,s)],sys.stdout,separators=(",",":"))
