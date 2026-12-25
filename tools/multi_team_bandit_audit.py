"""Independent replay and finite policy-class oracle for X89."""
import copy,hashlib,itertools,json,random,sys
from pathlib import Path
ARMS=("individual-global","group-global","group-local","broadcast-global","broadcast-local","central-global")
BUDGETS=(128,512,2048,8192)
STATES=list(itertools.product((0,1),repeat=4))
def decode(n):
    return tuple((n//(2**i))%2 for i in range(4))
def pack(bits):
    return sum(b*2**i for i,b in enumerate(bits))
def target(task,b):
    g=[sum(b[:2])%2,sum(b[2:])%2]
    if task=="cross":g.reverse()
    return (g[0],g[0],g[1],g[1])
def obs(b,arm):
    if arm=="individual-global":return tuple(b)
    if arm=="central-global":return (pack(b),)
    left,right=pack(b[:2]),pack(b[2:])
    if arm.startswith("broadcast"): return left+4*(sum(b[2:])%2),right+4*(sum(b[:2])%2)
    return left,right
def spec(arm):
    if arm=="individual-global":return 4,2,2,0
    if arm=="central-global":return 1,16,16,8
    return 2,(8 if arm.startswith("broadcast") else 4),4,(10 if arm.startswith("broadcast") else 8)
def joined(actions,arm):
    if arm=="central-global": return actions[0]
    if arm=="individual-global":return pack(actions)
    return actions[0]+4*actions[1]
def check_reward(task,b,action):
    y=decode(action);t=target(task,b)
    l=int(y[:2]==t[:2]); r=int(y[2:]==t[2:])
    return l,r,int(l==r==1)
def best(table,k,z,m):
    champion=0; c,w=table[k,z,0]
    for a in range(1,m):
        cc,ww=table[k,z,a]
        if ww*max(c,1)>w*max(cc,1): champion=a;c,w=cc,ww
    return champion
def replay(task,arm,seed):
    n,s,m,p=spec(arm)
    table={(k,z,a):[0,0] for k in range(n) for z in range(s) for a in range(m)}
    c_rng=random.Random(seed);a_rng=random.Random(seed+10000)
    trace=bytearray(); contexts=bytearray(); team=0;groups=[0,0];snap={}
    for i in range(1,8193):
        state=c_rng.randrange(16); b=decode(state);z=obs(b,arm);actions=[]
        for k,v in enumerate(z):
            actions.append(a_rng.randrange(m) if a_rng.random()<.25 else best(table,k,v,m))
        action=joined(actions,arm);g=check_reward(task,b,action)
        team+=g[2];groups[0]+=g[0];groups[1]+=g[1]
        contexts.append(state);trace.extend([state,action,*g])
        for k,(v,a) in enumerate(zip(z,actions)):
            c,w=table[k,v,a]; table[k,v,a]=[c+1,w+(g[k] if arm.endswith("-local") else g[2])]
        if i in BUDGETS:
            cnt=[[[table[k,v,a][0] for a in range(m)] for v in range(s)] for k in range(n)]
            wins=[[[table[k,v,a][1] for a in range(m)] for v in range(s)] for k in range(n)]
            outcomes=[]
            for c in range(16):
                b2=decode(c);act=joined([best(table,k,v,m) for k,v in enumerate(obs(b2,arm))],arm)
                outcomes.append([c,act,*check_reward(task,b2,act)])
            snap[i]=dict(task=task,arm=arm,seed=seed,episodes=i,updates=n*i,table_entries=n*s*m,payload_bits=p,feedback_observations=n*i,train_team=team,train_groups=groups[:],context_hash=hashlib.sha256(contexts).hexdigest(),trace_hash=hashlib.sha256(trace).hexdigest(),counts=cnt,wins=wins,outcomes=outcomes)
    return snap

def oracle(task):
    # Enumerate all deterministic local individual policies (2^2 each).
    local=0
    funcs=list(itertools.product((0,1),repeat=2))
    for tuplef in itertools.product(funcs,repeat=4):
        correct=sum(tuple(f[b[i]] for i,f in enumerate(tuplef))==target(task,b) for b in STATES)
        local=max(local,correct)
    # Enumerate two group policies separately (4^4 each), then use 16-bit masks
    # to count the success of every possible pair. No learned policies imported.
    masks=[[],[]]
    for k in range(2):
        for f in itertools.product(range(4),repeat=4):
            mask=0
            for i,b in enumerate(STATES):
                t=target(task,b)
                if f[pack(b[2*k:2*k+2])]==pack(t[2*k:2*k+2]):mask|=1<<i
            masks[k].append(mask)
    group=max((x&y).bit_count() for x in masks[0] for y in masks[1])
    # Construct observation->target tables for fully informative arms.
    for arm in ("broadcast-local","central-global"):
        seen={}
        for b in STATES:
            t=target(task,b)
            for k,z in enumerate(obs(b,arm)):
                a=pack(t) if arm=="central-global" else pack(t[2*k:2*k+2])
                assert seen.setdefault((k,z),a)==a
    return dict(individual=local,group=group,broadcast=16,central=16,individual_classes=4**4,group_classes=256**2)
def key(r):return r["task"],r["arm"],r["seed"],r["episodes"]
def validate(row,expected):
    assert row==expected
def main(path):
    rows=json.loads(Path(path).read_text()); keyed={key(r):r for r in rows}
    assert len(rows)==len(keyed)==2*6*8*4
    oracles={t:oracle(t) for t in ("local","cross")}
    aggregate={};outcomes=0;updates=0
    for t in ("local","cross"):
        for seed in range(890,898):
            expected_context={}
            for arm in ARMS:
                refs=replay(t,arm,seed)
                for budget,ref in refs.items():
                    r=keyed[t,arm,seed,budget];validate(r,ref)
                    assert expected_context.setdefault(budget,r["context_hash"])==r["context_hash"]
                    good=sum(x[-1] for x in r["outcomes"])
                    assert good<=oracles[t][arm.split("-")[0]]
                    aggregate.setdefault((t,arm,budget),[]).append([good,sum(x[2] for x in r["outcomes"]),sum(x[3] for x in r["outcomes"]),r["train_team"]])
                    outcomes+=16
                    if budget==8192:updates+=r["updates"]
    controls=[]
    ref=rows[0]
    for field in ("trace_hash","context_hash","updates","counts","wins","outcomes","train_team","payload_bits"):
        changed=copy.deepcopy(ref)
        if field in ("trace_hash","context_hash"):changed[field]="0"*64
        elif field in ("counts","wins"):changed[field][0][0][0]+=1
        elif field=="outcomes":changed[field][0][-1]^=1
        else:changed[field]+=1
        try:validate(changed,ref)
        except AssertionError:controls.append(field)
        else:raise AssertionError("corrupt receipt accepted")
    result={"/".join(map(str,k)):{"mean_success":sum(r[0] for r in v)/(16*len(v)),"min_success":min(r[0] for r in v)/16,"max_success":max(r[0] for r in v)/16,"mean_group0":sum(r[1] for r in v)/(16*len(v)),"mean_group1":sum(r[2] for r in v)/(16*len(v)),"mean_train_success":sum(r[3] for r in v)/(k[-1]*len(v))} for k,v in aggregate.items()}
    print(json.dumps(dict(oracles=oracles,checkpoints=len(rows),eval_outcomes=outcomes,training_episodes=2*6*8*8192,entity_updates=updates,controls=controls,aggregate=result),sort_keys=True))
if __name__=="__main__":main(sys.argv[1])
