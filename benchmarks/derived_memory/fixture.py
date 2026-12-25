"""Generated development workload. No external or private data."""
import random
from derived_memory import View
OPS=("count","sum","min","max","bag")
POLICIES=("always","global","row","scan","indexed")
def workload(seed,width):
    rng=random.Random(seed)
    initial={i:(rng.randrange(8),rng.randrange(-50,51),rng.randrange(100)) for i in range(256)}
    state=dict(initial);nextid=256;steps=[]
    views=[View(g,op) for g in [None,*range(8)] for op in OPS]
    for t in range(160):
        changes=[]
        for j in range(width):
            mode=(t*width+j)%5
            if mode==0:
                rid=nextid;nextid+=1;old=None;new=(rng.randrange(8),rng.randrange(-50,51),rng.randrange(100))
            else:
                rid=rng.choice(sorted(state));old=state[rid];g,v,m=old
                if mode==1:new=None
                elif mode==2:new=((g+rng.randrange(1,8))%8,v,m)
                elif mode==3:new=(g,v+rng.choice([-3,-1,1,3]),m)
                else:new=(g,v,m+1)
            changes.append((rid,old,new))
            if new is None:del state[rid]
            else:state[rid]=new
        steps.append((changes,rng.sample(range(len(views)),24)))
    return initial,views,steps
