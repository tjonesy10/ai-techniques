"""X89 cooperative single-step contextual-bandit learners (stdlib)."""
import hashlib,json,random,sys,time
from pathlib import Path

ARMS=("individual-global","group-global","group-local","broadcast-global","broadcast-local","central-global")
CHECK=(128,512,2048,8192)
SEEDS=range(890,898)
def observations(x,arm):
    if arm=="individual-global": return [(x>>j)&1 for j in range(4)]
    if arm=="central-global": return [x]
    a,b=x&3,x>>2
    if arm.startswith("broadcast"):
        return [a+4*(((b>>1)^b)&1),b+4*(((a>>1)^a)&1)]
    return [a,b]
def shape(arm):
    if arm=="individual-global": return 4,2,2,1,0
    if arm=="central-global": return 1,16,16,4,8
    if arm.startswith("broadcast"): return 2,8,4,2,10
    return 2,4,4,2,8
def reward(task,x, action):
    a=((x>>1)^x)&1; b=((x>>3)^(x>>2))&1
    if task=="cross": a,b=b,a
    first=int((action&3)==3*a); second=int((action>>2)==3*b)
    return first,second,first*second
def greedy(count,win):
    return max(range(len(count)),key=lambda a: win[a]/count[a] if count[a] else 0)
def run(task,arm,seed):
    n,s,a,bits,payload=shape(arm); count=[[[0]*a for _ in range(s)] for _ in range(n)]; win=[[[0]*a for _ in range(s)] for _ in range(n)]
    obs_rng=random.Random(seed); action_rng=random.Random(seed+10000)
    digest=hashlib.sha256(); ctx=hashlib.sha256(); team=0; group=[0,0]; rows=[]
    for i in range(1,CHECK[-1]+1):
        x=obs_rng.randrange(16); obs=observations(x,arm)
        acts=[action_rng.randrange(a) if action_rng.random()<.25 else greedy(count[j][z],win[j][z]) for j,z in enumerate(obs)]
        joint=sum(v<<(bits*j) for j,v in enumerate(acts))
        g0,g1,ok=reward(task,x,joint); team+=ok;group[0]+=g0;group[1]+=g1
        ctx.update(bytes([x]));digest.update(bytes([x,joint,g0,g1,ok]))
        for j,(z,act) in enumerate(zip(obs,acts)):
            count[j][z][act]+=1
            win[j][z][act]+=(g0,g1)[j] if arm.endswith("-local") else ok
        if i in CHECK:
            outcomes=[]
            for y in range(16):
                dec=sum(greedy(count[j][z],win[j][z])<<(j*bits) for j,z in enumerate(observations(y,arm)))
                outcomes.append([y,dec,*reward(task,y,dec)])
            rows.append(dict(task=task,arm=arm,seed=seed,episodes=i,updates=i*n,table_entries=n*s*a,payload_bits=payload,feedback_observations=i*n,train_team=team,train_groups=group[:],context_hash=ctx.hexdigest(),trace_hash=digest.hexdigest(),counts=[[v[:] for v in z] for z in count],wins=[[v[:] for v in z] for z in win],outcomes=outcomes))
    return rows
def main(path):
    rows=[];timing={}
    for task in ("local","cross"):
        for arm in ARMS:
            start=time.process_time()
            for seed in SEEDS: rows.extend(run(task,arm,seed))
            timing[task+"/"+arm]=time.process_time()-start
    Path(path).write_text(json.dumps(rows,separators=(",",":"),sort_keys=True)+"\n")
    print(json.dumps(timing,sort_keys=True))
if __name__=="__main__": main(sys.argv[1])
