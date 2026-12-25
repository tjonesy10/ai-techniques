"""X88 frozen candidate. Standard library, no external data."""
import hashlib, json, random, sys, time
from pathlib import Path

GAMMA=.95
ARMS=("base","shaped","init","naive")
CHECK=(256,1024,4096,16384)
SEEDS=range(880,888)
DIR=((1,0),(-1,0),(0,1),(0,-1))
GOAL=(8,8)
def cells(kind):
    return [(x,y) for y in range(9) for x in range(9) if not (kind=="wall" and x==4 and y>0)]
def phi(s):
    return -.04*(16-s[0]-s[1])
def pick(q):
    return next(i for i,v in enumerate(q) if v>=max(q)-1e-10)
def train(kind,arm,seed):
    grid=cells(kind); allowed=set(grid); starts=[s for s in grid if s!=GOAL]
    resets=random.Random(seed); acts=random.Random(seed+10000)
    q={s:[phi(s) if arm=="init" else 0.]*4 for s in grid}
    nxt={(s,a):(z if (z:=(s[0]+dx,s[1]+dy)) in allowed else s) for s in grid for a,(dx,dy) in enumerate(DIR)}
    s=resets.choice(starts); age=0; wins=0; digest=hashlib.sha256(); out=[]
    for i in range(1,CHECK[-1]+1):
        a=acts.randrange(4) if acts.random()<.2 else pick(q[s])
        z=nxt[s,a]; done=z==GOAL; r=1. if done else -.02
        if arm=="shaped": r+=GAMMA*phi(z)-phi(s)
        if arm=="naive" and phi(z)>phi(s)+1e-10: r+=.30
        q[s][a]+=.25*(r+(0 if done else GAMMA*max(q[z]))-q[s][a])
        digest.update(bytes((s[0],s[1],a,z[0],z[1])))
        age+=1; wins+=done; s=z
        if done or age==64: s=resets.choice(starts); age=0
        if i in CHECK:
            out.append({"kind":kind,"arm":arm,"seed":seed,"steps":i,"train_goals":wins,"trace":digest.hexdigest(),"q":[q[s][:] for s in grid]})
    return out
def evaluate(row):
    grid=cells(row["kind"]); allowed=set(grid); policy={s:pick(q) for s,q in zip(grid,row["q"])}
    outcomes=[]
    for start in grid:
        if start==GOAL: continue
        s=start
        for n in range(1,65):
            dx,dy=DIR[policy[s]]; z=(s[0]+dx,s[1]+dy)
            s=z if z in allowed else s
            if s==GOAL: break
        outcomes.append([*start,s==GOAL,n])
    return outcomes
def main(path):
    rows=[]; timing={}
    for kind in ("open","wall"):
        for arm in ARMS:
            begin=time.process_time()
            for seed in SEEDS:
                for row in train(kind,arm,seed):
                    row["outcomes"]=evaluate(row); rows.append(row)
            timing[kind+"/"+arm]=time.process_time()-begin
    Path(path).write_text(json.dumps(rows,separators=(",",":"),sort_keys=True)+"\n")
    print(json.dumps(timing,sort_keys=True))
if __name__=="__main__": main(sys.argv[1])
