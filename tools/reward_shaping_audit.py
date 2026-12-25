"""Independent X88 audit. Rebuild grid, learners, and policy receipts."""
import copy, hashlib, json, random, sys
from collections import deque
from pathlib import Path
ARMS=("base","shaped","init","naive")
BUDGETS=(256,1024,4096,16384)
def world(name):
    nodes=[n for n in range(81) if not(name=="wall" and n%9==4 and n>=9)]
    graph={}
    for n in nodes:
        x,y=n%9,n//9
        dest=[n+1 if x<8 else n,n-1 if x else n,n+9 if y<8 else n,n-9 if y else n]
        graph[n]=[m if m in nodes else n for m in dest]
    dist={80:0}; queue=deque([80])
    while queue:
        n=queue.popleft()
        for m in graph[n]:
            if m not in dist: dist[m]=dist[n]+1; queue.append(m)
    assert len(dist)==len(nodes)
    return nodes,graph,dist
def potential(n): return -0.04*(16-n%9-n//9)
def argmax(values):
    high=max(values)
    return min(i for i,v in enumerate(values) if abs(high-v)<=1e-10)
def independent_replay(name,arm,seed):
    nodes,g,d=world(name); starts=nodes[:-1]
    q=[[potential(n) if arm=="init" else 0. for _ in range(4)] for n in range(81)]
    a_rng=random.Random(seed+10000); s_rng=random.Random(seed)
    n=s_rng.choice(starts); count=0; age=0; traces=bytearray(); snapshots={}
    for step in range(1,16385):
        action=a_rng.randrange(4) if a_rng.random()<.2 else argmax(q[n])
        m=g[n][action]; terminal=m==80; actual=1 if terminal else -.02
        bonus=(.95*potential(m)-potential(n)) if arm=="shaped" else (.30 if arm=="naive" and (m%9+m//9)>(n%9+n//9) else 0)
        target=actual+bonus+(0 if terminal else .95*max(q[m]))
        q[n][action]=.75*q[n][action]+.25*target
        traces.extend([n%9,n//9,action,m%9,m//9])
        count+=terminal; age+=1
        n=m
        if terminal or age==64: n=s_rng.choice(starts); age=0
        if step in BUDGETS:
            snapshots[step]=(count,hashlib.sha256(traces).hexdigest(),[q[n][:] for n in nodes])
    return snapshots
def result(row,expected):
    nodes,g,d=world(row["kind"])
    assert row["steps"] in BUDGETS and row["seed"] in range(880,888) and row["arm"] in ARMS
    count,trace,qs=expected
    assert row["train_goals"]==count and row["trace"]==trace
    assert len(row["q"])==len(qs)
    for actual,ref in zip(row["q"],qs):
        assert len(actual)==4 and all(abs(a-b)<1e-8 for a,b in zip(actual,ref))
    policy=dict(zip(nodes,map(argmax,row["q"])))
    expected_out=[]
    for start in nodes[:-1]:
        n=start; length=0
        while n!=80 and length<64:
            n=g[n][policy[n]]; length+=1
        expected_out.append([start%9,start//9,n==80,length])
    assert expected_out==row["outcomes"]
    return [sum(r[2] for r in expected_out),sum(r[2] and r[3]==d[s] for s,r in zip(nodes[:-1],expected_out)),sum(r[3] for r in expected_out),len(expected_out)]
def oracle(name):
    nodes,g,d=world(name); vals={a:{n:0. for n in nodes} for a in ("base","shaped","naive")}
    disagreements=0; count=0; error=0.; naive_initial=0
    for h in range(1,65):
        old=vals; vals={a:{80:0.} for a in old}
        for n in nodes[:-1]:
            scores={}
            for arm in old:
                arr=[]
                for m in g[n]:
                    reward=1. if m==80 else -.02
                    if arm=="shaped": reward+=.95*(0 if h==1 else potential(m))-potential(n)
                    if arm=="naive" and m%9+m//9>n%9+n//9: reward+=.30
                    arr.append(reward+.95*old[arm][m])
                vals[arm][n]=max(arr)
                scores[arm]={i for i,v in enumerate(arr) if abs(v-max(arr))<1e-9}
            error=max(error,abs(vals["shaped"][n]-vals["base"][n]+potential(n)))
            assert scores["base"]==scores["shaped"]
            disagreements+=scores["naive"]!=scores["base"]; count+=1
            if h==64:
                naive_initial+=scores["naive"]!=scores["base"]
                assert all(d[m]==d[n]-1 for i,m in enumerate(g[n]) if i in scores["base"])
    return dict(state_horizons=count,naive_disagreements=disagreements,naive_at_64=naive_initial,max_value_error=error)
def main(input_path):
    rows=json.loads(Path(input_path).read_text())
    expected_keys={(kind,a,s,b) for kind in ("open","wall") for a in ARMS for s in range(880,888) for b in BUDGETS}
    by_key={(r["kind"],r["arm"],r["seed"],r["steps"]):r for r in rows}
    assert len(rows)==len(by_key) and set(by_key)==expected_keys
    stats={}; max_equiv=0.; records=0
    for kind in ("open","wall"):
        nodes,_,_=world(kind)
        for arm in ARMS:
            for seed in range(880,888):
                refs=independent_replay(kind,arm,seed)
                for b in BUDGETS:
                    r=by_key[kind,arm,seed,b]
                    metrics=result(r,refs[b]); records+=metrics[-1]
                    stats.setdefault((kind,arm,b),[]).append(metrics)
        for seed in range(880,888):
            for b in BUDGETS:
                a=by_key[kind,"shaped",seed,b]; z=by_key[kind,"init",seed,b]
                assert a["trace"]==z["trace"] and a["outcomes"]==z["outcomes"] and a["train_goals"]==z["train_goals"]
                max_equiv=max(max_equiv,max(abs(v+potential(n)-w) for n,left,right in zip(nodes,a["q"],z["q"]) for v,w in zip(left,right)))
    assert max_equiv<1e-8
    r=rows[0]; ref=independent_replay(r["kind"],r["arm"],r["seed"])[r["steps"]]
    controls=[]
    for name in ("hash","q","count","success","length"):
        bad=copy.deepcopy(r)
        if name=="hash": bad["trace"]="0"*64
        if name=="q": bad["q"][0][0]+=1
        if name=="count": bad["train_goals"]+=1
        if name=="success": bad["outcomes"][0][2]=not bad["outcomes"][0][2]
        if name=="length": bad["outcomes"][0][3]+=1
        try: result(bad,ref)
        except AssertionError: controls.append(name)
        else: raise AssertionError("accepted corruption "+name)
    aggregate={"/".join(map(str,k)):{"success":sum(r[0] for r in v)/sum(r[3] for r in v),"optimal":sum(r[1] for r in v)/sum(r[3] for r in v),"mean_steps":sum(r[2] for r in v)/sum(r[3] for r in v)} for k,v in stats.items()}
    print(json.dumps(dict(policy_rows=len(rows),outcomes=records,training_transitions=2*4*8*16384,equiv_max_error=max_equiv,controls=controls,oracle={k:oracle(k) for k in ("open","wall")},aggregate=aggregate),sort_keys=True))
if __name__=="__main__": main(sys.argv[1])
