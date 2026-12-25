"""X92 candidate: balanced Monte Carlo evaluation of contingent policies."""
import json, random, sys
from collections import Counter
from fractions import Fraction as F

MIXES=("mild","severe")
BUDGETS=(4,16,64,256)
SEEDS=range(920,928)
def outcome(m,c,p,u,v):
    r=p//4
    ambiguous=u < (20+5*c if r==0 else 10+3*c)
    a=(p//2)%2 if not ambiguous else p%2
    if not a: return 5-r
    fail=(12+2*c+20*ambiguous if m=="mild" else 2+c+6*ambiguous)
    return (-1 if m=="mild" else -20)-r if v<fail else 10+c%3-r

def scores(h):
    n=sum(h.values())
    mean=F(sum(x*k for x,k in h.items()),n)
    neg=F(sum(k for x,k in h.items() if x<0),n)
    mass=F(n,10); remain=mass; total=0
    for x,k in sorted(h.items()):
        take=min(remain,k); total+=take*x; remain-=take
        if not remain: break
    return mean,mean-5*neg,total/mass

def fit():
    out=[]
    for m in MIXES:
        for seed in SEEDS:
            rng=random.Random(seed)
            counts=[[Counter() for _ in range(8)] for _ in range(8)]
            for block in range(1,257):
                for c in range(8):
                    for p in range(8):
                        counts[c][p][outcome(m,c,p,rng.randrange(100),rng.randrange(100))]+=1
                if block not in BUDGETS: continue
                for c in range(8):
                    vals=[scores(h) for h in counts[c]]
                    selected=[max(range(8),key=lambda p:(vals[p][j],vals[p][0],-p)) for j in range(3)]
                    out.append(dict(mix=m,seed=seed,blocks=block,context=c,counts=[sorted(h.items()) for h in counts[c]],selected=selected,estimates=[[str(v) for v in t] for t in vals]))
    return out
if __name__=="__main__":
    with open(sys.argv[1],"w") as f: json.dump(fit(),f,separators=(",",":"))
