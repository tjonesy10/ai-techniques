"""Independent outcome and finite-horizon oracle audit; no candidate imports."""
import copy, json, sys
from functools import lru_cache
from collections import defaultdict
from statistics import mean
def simulate(policy,x,goal,flip,arm):
    t=cost=decisions=stale=checks=0
    while t<14 and x!=goal:
        a=policy[18*t+2*x+int(goal==8)]
        assert 0<=a<(2 if arm=="primitive" else 4)
        length=1 if a<2 else 3
        sign=1 if a in (1,3) else -1
        old_goal=goal
        decisions+=1
        for _ in range(length):
            stale+=int(goal!=old_goal and sign*(goal-x)<0)
            x=min(8,max(0,x+sign)); t+=1; cost+=1
            if flip and t==2: goal=8-goal
            if x==goal or t==14: break
            if arm=="interrupt" and a>=2:
                checks+=1
                if goal!=old_goal: break
    success=x==goal
    return [-cost-(0 if success else 15),success,t,decisions,stale,checks]
@lru_cache(None)
def oracle(x,g,t,task):
    if x==g:return 0
    if t==14:return -15
    vals=[]
    for sign in (-1,1):
        y=min(8,max(0,x+sign))
        goals=(g,8-g) if task=="changing" and t==1 else (g,)
        vals.append(-1+mean(oracle(y,h,t+1,task) for h in goals))
    return max(vals)
def check(row):
    task,arm=row["task"],row["arm"]
    assert len(row["policy"])==252 and all(type(a)==int and 0<=a<(2 if arm=="primitive" else 4) for a in row["policy"])
    assert row["updates"]<=row["budget"]<=3*row["updates"]
    assert row["checks"]<=row["budget"] and (arm=="interrupt" or row["checks"]==0)
    expected=[]
    for x in range(2,7):
        for g in (0,8):
            for f in range(1+(task=="changing")):
                expected.append([x,g,f,*simulate(row["policy"],x,g,f,arm)])
    assert expected==row["outcomes"]
    assert mean(o[3] for o in expected)<=mean(oracle(x,g,0,task) for x in range(2,7) for g in (0,8))+1e-9
def main():
    rows=json.load(open(sys.argv[1])); assert len(rows)==192
    seen=set(); groups=defaultdict(list)
    for r in rows:
        k=(r["task"],r["arm"],r["seed"],r["budget"]);assert k not in seen;seen.add(k)
        check(r);groups[(r["task"],r["arm"],r["budget"])].append(r)
    assert seen=={(t,a,s,b) for t in ("stable","changing") for a in ("primitive","fixed","interrupt") for s in range(900,908) for b in (1024,4096,16384,32768)}
    controls=[]
    for column in range(3,9):
        r=copy.deepcopy(rows[0]);r["outcomes"][0][column]+=1
        try:check(r)
        except AssertionError:controls.append(column)
    assert len(controls)==6
    summary={}
    for k,rr in groups.items():
        means=[mean(o[3] for o in r["outcomes"]) for r in rr]
        o=[o for r in rr for o in r["outcomes"]]
        summary["/".join(map(str,k))]=dict(mean_return=mean(means),min_seed=min(means),max_seed=max(means),success=mean(o[4] for o in o),steps=mean(o[5] for o in o),decisions=mean(o[6] for o in o),stale=mean(o[7] for o in o),checks=mean(o[8] for o in o),train_updates=mean(r["updates"] for r in rr),train_checks=mean(r["checks"] for r in rr))
    print(json.dumps(dict(aggregate=summary,rows=len(rows),outcomes=sum(len(r["outcomes"]) for r in rows),training_steps=48*32768,controls=controls,oracle={t:mean(oracle(x,g,0,t) for x in range(2,7) for g in (0,8)) for t in ("stable","changing")}),indent=2))
if __name__=="__main__":main()
