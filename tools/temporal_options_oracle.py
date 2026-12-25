"""Post-run explicit option-oracle cross-check, independent of candidate."""
from functools import lru_cache
from temporal_options_audit import oracle
from statistics import mean
@lru_cache(None)
def value(x,g,t,task,arm):
    if x==g:return 0.
    if t==14:return -15.
    def rollout(x,g,t,d,remaining,initial):
        y=max(0,min(8,x+d))
        nxt=t+1
        goals=(g,8-g) if task=="changing" and nxt==2 else (g,)
        results=[]
        for goal in goals:
            if y==goal: future=0
            elif nxt==14: future=-15
            elif remaining==1 or (arm=="interrupt" and goal!=initial):
                future=value(y,goal,nxt,task,arm)
            else: future=rollout(y,goal,nxt,d,remaining-1,initial)
            results.append(-1+future)
        return mean(results)
    return max(rollout(x,g,t,d,n,g) for d in (-1,1) for n in (1,3))
if __name__=="__main__":
    checked=0
    for t in range(15):
        for x in range(9):
            for g in (0,8):
                for task in ("stable","changing"):
                    for arm in ("fixed","interrupt"):
                        assert value(x,g,t,task,arm)==oracle(x,g,t,task)
                        checked+=1
    print(checked)
