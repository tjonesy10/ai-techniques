"""Best-first branch-and-bound with honest coverage-only stopping."""
from fractions import Fraction
import heapq
from src.composition import search

def solve(task,bound="fractional",cap=8191,tolerance=None):
    if bound not in ("union","fractional") or cap<0:raise ValueError("invalid budget")
    n=len(task["components"])
    costs=[x["cost"] for x in task["components"]]
    covers=[sum(1<<i for i in x["covers"]) for x in task["components"]]
    weights=task["weights"];budget=task["budget"]
    incompatible=[0]*n
    for i,j in task["conflicts"]:
        incompatible[i]|=1<<j;incompatible[j]|=1<<i
    def weight(mask):return sum(w for i,w in enumerate(weights) if mask>>i&1)
    initial=search(task,"greedy",160)
    best=tuple(initial["score"]);bestmask=sum(1<<i for i in initial["ids"])
    heap=[];audit=[];expanded=0;updates=0
    def add(k,mask,cov,cost):
        nonlocal best,bestmask,updates
        current=(weight(cov),-cost);updates+=1
        if current>best:best,bestmask=current,mask
        remaining=budget-cost
        options=[i for i in range(k,n) if costs[i]<=remaining and not incompatible[i]&mask]
        union=cov
        for i in options:union|=covers[i]
        upper=weight(union)
        if bound=="fractional":
            pairs=sorted(((Fraction(weight(covers[i]&~cov),costs[i]),costs[i]) for i in options),reverse=True)
            fractional=Fraction(current[0]);left=remaining
            for density,c in pairs:
                take=min(left,c);fractional+=density*take;left-=take
                if not left:break
            upper=min(upper,fractional.numerator//fractional.denominator)
        ub=(upper,-cost)
        audit.append((k,mask,ub))
        if ub>best:heapq.heappush(heap,(-ub[0],-ub[1],k,mask,cov,cost))
    add(0,0,0,0)
    reason=None
    while heap:
        top=(-heap[0][0],-heap[0][1])
        if top<=best:reason="exact";break
        if tolerance is not None and top[0]-best[0]<=tolerance:reason="coverage_gap";break
        if expanded>=cap:reason="budget";break
        _,_,k,mask,cov,cost=heapq.heappop(heap);expanded+=1
        if k==n:continue
        add(k+1,mask,cov,cost)
        if cost+costs[k]<=budget and not incompatible[k]&mask:
            add(k+1,mask|(1<<k),cov|covers[k],cost+costs[k])
    if reason is None:reason="exact"
    upper=max(best,(-heap[0][0],-heap[0][1])) if heap else best
    return {"ids":[i for i in range(n) if bestmask>>i&1],"score":list(best),"upper":list(upper),
            "reason":reason,"expanded_nodes":expanded,"bound_evaluations":len(audit),"candidate_scores":updates,
            "greedy_calls":initial["attempts"],"audit":audit}
