"""X112: bounded mismatch bands, plausible corruption, and guarded expansion."""
import argparse,hashlib,json,random,resource,time
from collections import defaultdict
from pathlib import Path
try:
    from tools.active_specification_query import DOMAIN,INITIAL,COST,codes,family,signature
except ModuleNotFoundError:
    from active_specification_query import DOMAIN,INITIAL,COST,codes,family,signature

POLICIES=('expanded1-uniform','expanded1-cost','expanded2-cost','small1-cost','small2-cost','lazy1-guard','lazy2-guard')
BUDGETS=(8,16,32,48)
def alt(part,truth,mask=None):
    counts=[((v if mask is None else v&mask).bit_count(),y) for y,v in part.items() if y!=truth and (v if mask is None else v&mask)]
    return min(counts,key=lambda t:(-t[0],t[1]))[1] if counts else None
def init(fam,k):
    return [(1<<len(fam[0]))-1]+[0]*k
def update(bands,p):
    return [bands[0]&p]+[(bands[j]&p)|(bands[j-1]&~p) for j in range(1,len(bands))]
def total(bands):
    return sum(z.bit_count() for z in bands)
def select(bands,used,remaining,parts,uniform=None):
    if uniform is not None:
        return next((q for q in uniform if q not in used and COST[q]<=remaining),None),0,0
    counts=[s.bit_count() for s in bands];best=None;num=den=0;work=intersections=0
    for q,part in enumerate(parts):
        if q in used or COST[q]>remaining:continue
        work+=1;intersections+=len(part)*len(bands)
        gain=sum(4**j*(n-max((s&v).bit_count() for v in part.values())) for j,(s,n) in enumerate(zip(bands,counts)))
        d=COST[q]
        if best is None or gain*den>num*d or gain*den==num*d and (d,q)<(den,best):best=q;num=gain;den=d
    return best,work,intersections
def solve(policy,budget,first,observe,small,expanded,order):
    k=2 if '2-' in policy else 1;lazy=policy.startswith('lazy');using_small=lazy or policy.startswith('small');fam=small if using_small else expanded
    bands=update(init(fam,k),fam[2][INITIAL].get(first,0));history=[(INITIAL,first)]
    used={INITIAL};spent=work=intersections=errors=fallbacks=0;trace=[];switch_at=None
    while True:
        n=total(bands);q=None
        if n>1:
            q,w,c=select(bands,used,budget-spent,fam[2],order if policy=='expanded1-uniform' else None);work+=w;intersections+=c
        if n<=1 or q is None:
            if lazy and using_small:
                using_small=False;fam=expanded;switch_at=len(trace);bands=init(fam,k)
                for i,y in history:bands=update(bands,fam[2][i].get(y,0))
                continue
            break
        y,err,fall=observe(q,len(trace)+1);history.append((q,y));used.add(q);spent+=COST[q];errors+=err;fallbacks+=fall
        bands=update(bands,fam[2][q].get(y,0))
        trace.append([q,list(y),COST[q],[s.bit_count() for s in bands],using_small,err,fall])
    n=total(bands);selection=None
    if n==1:selection=fam[0][next(s for s in bands if s).bit_length()-1]
    assert not (lazy and using_small)
    return dict(selection=selection,final_candidates=n,final_bands=[s.bit_count() for s in bands],query_cost=spent,queries=len(trace),query_evaluations=work,partition_intersections=intersections,switch_at=switch_at,paid_errors=errors,fallbacks=fallbacks,trace=trace)
def run(out):
    st=time.perf_counter();two,three,four=map(codes,(2,3,4));small=family(two+three);expanded=family(two+three+four);prep=time.perf_counter()-st
    targets=sorted(three,key=lambda c:(hashlib.sha256(('X111:'+c).encode()).digest(),c))[128:256]+sorted(four,key=lambda c:(hashlib.sha256(('X112:'+c).encode()).digest(),c))[:64]
    truths={c:signature(c) for c in targets};smallset=set(small[1]);records=[];timing=defaultdict(float)
    for code in targets:
        truth=truths[code];first=alt(expanded[2][INITIAL],truth[INITIAL])
        if first is None:first=truth[INITIAL]
        initial_error=int(first!=truth[INITIAL]);observed_mask=expanded[2][INITIAL].get(first,0)
        order=[i for i in range(len(DOMAIN)) if i!=INITIAL];random.Random(int(hashlib.sha256(('X112-order:'+code).encode()).hexdigest()[:16],16)).shuffle(order)
        for regime in ('plausible1','plausible2'):
            def observe(q,n):
                val=truth[q];fall=0
                if regime=='plausible2' and n==1:
                    a=alt(expanded[2][q],val,observed_mask)
                    if a is None:a=alt(expanded[2][q],val);fall=1
                    if a is not None:return a,1,fall
                return val,0,fall
            for b in BUDGETS:
                for p in POLICIES:
                    begin=time.perf_counter();r=solve(p,b,first,observe,small,expanded,order);timing[p]+=time.perf_counter()-begin
                    sel=r['selection'];outcome='abstain' if sel is None else 'correct' if signature(sel)==truth else 'wrong'
                    records.append(dict(target=code,regime=regime,budget=b,policy=p,inside_small=truth in smallset,initial_observation=list(first),initial_error=initial_error,outcome=outcome,**r))
    out.mkdir(exist_ok=True,parents=True)
    (out/'receipt.json').write_text(json.dumps(records,separators=(',',':')))
    report={'target_codes':len(targets),'target_unique':len(set(truths.values())),'targets_outside_small':sum(x not in smallset for x in truths.values()),'small_classes':len(small[0]),'expanded_classes':len(expanded[0]),'prep_s':prep,'policy_s':dict(timing),'elapsed_s':time.perf_counter()-st,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'timing.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);z=p.parse_args();run(z.out)
