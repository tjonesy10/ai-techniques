"""Independent X75 verifier: recursive rational values and separate rollouts."""
import json, sys, random, copy
from fractions import Fraction as F
from functools import lru_cache
from pathlib import Path
from collections import defaultdict
PROBS={"A":(85,55),"B":(60,85)}
METHODS=("safe","shortcut","oracle","offline_q","offline_model","online_q","sarsa","online_model")
BUDGETS=(128,512,2048)
SEEDS=range(110,118)

def rational(m,policy=None):
    @lru_cache(None)
    def value(s,h):
        if s==5:return F(1)
        if s==6 or h==0:return F(0)
        def v(a):
            p=F(PROBS[m][a],100)
            return p*value(min(5,s+1+a),h-1)+(1-p)*value(s if a==0 else 6,h-1)
        return max(v(0),v(1)) if policy is None else v(policy[h-1][s])
    return value(0,7)

def replay(m,policy,seed):
    randoms=random.Random(seed+10000)
    finished=steps=0
    for _ in range(256):
        draws=[randoms.random()*100 for _ in range(7)]
        pos=0
        for i,u in enumerate(draws):
            if pos in (5,6):break
            a=policy[6-i][pos];steps+=1
            if u<PROBS[m][a]:pos=min(5,pos+a+1)
            elif a:pos=6
        finished+=pos==5
    return finished,steps

def check(row):
    m,b,se,k=row["mix"],row["budget"],row["seed"],row["method"]
    pi=row["policy"];tr=row["train"]
    assert len(pi)==7 and all(len(line)==5 and all(type(a)==int and a in (0,1) for a in line) for line in pi)
    exact=rational(m,pi);best=rational(m)
    assert abs(float(exact)-row["exact"])<1e-11 and exact<=best
    if k=="oracle":assert exact==best
    if k in ("safe","shortcut"): assert all(a==int(k=="shortcut") for line in pi for a in line)
    assert replay(m,pi,se)==(row["wins"],row["eval_steps"])
    assert tr["transitions"]==(0 if k in METHODS[:3] else b)
    assert 0<=tr["training_success"]<=tr["completed"]<=tr["transitions"]
    assert 0<=tr["support"]<=10
    assert tr["replans"]==(b//64 if k=="online_model" else 1 if k=="offline_model" else 0)

def check_keys(rows):
    keys={(r["mix"],r["budget"],r["seed"],r["method"]) for r in rows}
    expected={(m,b,s,k) for m in PROBS for b in BUDGETS for s in SEEDS for k in METHODS}
    assert keys==expected and len(rows)==len(expected)
def audit(rows):
    check_keys(rows)
    logged={}
    for r in rows:
        check(r)
        if r["method"].startswith("offline"):
            key=(r["mix"],r["budget"],r["seed"])
            sig={k:v for k,v in r["train"].items() if k!="replans"}
            assert key not in logged or logged[key]==sig
            logged[key]=sig
    groups=defaultdict(list)
    for r in rows:groups[(r["mix"],r["budget"],r["method"])].append(r)
    agg={}
    for (m,b,k),rs in groups.items():
        agg.setdefault(m,{}).setdefault(str(b),{})[k]={
            "mean_exact":round(sum(r["exact"] for r in rs)/len(rs),6),
            "min_exact":round(min(r["exact"] for r in rs),6),
            "max_exact":round(max(r["exact"] for r in rs),6),
            "wins":sum(r["wins"] for r in rs),
            "eval_steps":sum(r["eval_steps"] for r in rs),
            "training_transitions":sum(r["train"]["transitions"] for r in rs),
            "training_success":sum(r["train"]["training_success"] for r in rs)}
    original=next(r for r in rows if r["method"]=="offline_model")
    controls=[]
    for name in ("probability","action","rollouts","budget","replans","missing_row"):
        bad=copy.deepcopy(original)
        if name=="probability":bad["exact"]+=.1
        elif name=="action":bad["policy"][0][0]=2
        elif name=="rollouts":bad["wins"]+=1
        elif name=="budget":bad["train"]["transitions"]+=1
        elif name=="replans":bad["train"]["replans"]+=1
        else:
            try:check_keys(rows[:-1])
            except AssertionError:controls.append(name);continue
            raise AssertionError(name+' not rejected')
        try:check(bad)
        except AssertionError:controls.append(name)
        else:raise AssertionError(name+" not rejected")
    return {"rows":len(rows),"rollouts":len(rows)*256,"controls_rejected":controls,"aggregates":agg}
if __name__=="__main__":
    raw=json.loads(Path(sys.argv[1]).read_text())
    report=audit(raw)
    Path(sys.argv[2]).write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
    print(report["rows"],report["rollouts"],report["controls_rejected"])
