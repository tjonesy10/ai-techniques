"""X111 finite grammar, one-error version space, and cost-aware read-only queries."""
import argparse,hashlib,itertools,json,random,resource,time
from collections import defaultdict
from pathlib import Path
OPS='ABCDEFGH'
DOMAIN=list(itertools.product(range(-2,3),repeat=3))
INITIAL=DOMAIN.index((0,1,2))
COST=[1+sum(abs(v) for v in x) for x in DOMAIN]
BUDGETS=(4,8,16,32)
POLICIES=('passive','uniform','fixed-rich','balance','cost-aware','fragile','narrow')
RICH=[DOMAIN.index(x) for x in [(-2,0,1),(2,-1,0),(-2,-2,2),(0,0,0)]]
def transform(x,op):
    if op=='A':return x[::-1]
    if op=='B':return tuple(sorted(x))
    if op=='C':return x[1:]+x[:1]
    if op=='D':return x[-1:]+x[:-1]
    if op=='E':return tuple(-i for i in x)
    if op=='F':return tuple(abs(i) for i in x)
    if op=='G':return tuple(i+1 for i in x)
    if op=='H':return tuple(i*2 for i in x)
    raise ValueError(op)
def apply(code,x):
    for c in code:x=transform(x,c)
    return x
def signature(code):return tuple(apply(code,x) for x in DOMAIN)
def codes(n):return [''.join(c) for c in itertools.product(OPS,repeat=n)]
def family(cs):
    unique={}
    for c in sorted(cs):unique.setdefault(signature(c),c)
    sigs=list(unique);names=list(unique.values());part=[]
    for i in range(len(DOMAIN)):
        d=defaultdict(int)
        for j,s in enumerate(sigs):d[s[i]]|=1<<j
        part.append(dict(d))
    return names,sigs,part
def choose(policy,z,o,used,remaining,part,order):
    if policy=='passive':return None,0
    if policy in ('uniform','fixed-rich'):
        for q in order:
            if q not in used and COST[q]<=remaining:return q,0
        return None,0
    n0=z.bit_count();n1=o.bit_count();best=None;num=den=0;work=0
    for q,p in enumerate(part):
        if q in used or COST[q]>remaining:continue
        work+=1;m0=max((z&v).bit_count() for v in p.values());m1=max((o&v).bit_count() for v in p.values())
        gain=4*(n1-m1)+(n0-m0);d=COST[q] if policy in ('cost-aware','fragile','narrow') else 1
        if best is None or gain*den>num*d or gain*den==num*d and (COST[q],q)<(COST[best],best):best=q;num=gain;den=d
    return best,work
def solve(policy,budget,first,observe,fam,order):
    names,sigs,part=fam;allmask=(1<<len(names))-1;z=part[INITIAL].get(first,0);o=allmask^z if policy!='fragile' else 0
    init=(z|o).bit_count();used={INITIAL};spent=work=0;trace=[]
    while (z|o).bit_count()>1:
        q,w=choose(policy,z,o,used,budget-spent,part,order);work+=w
        if q is None:break
        y=observe(q,len(trace)+1);used.add(q);spent+=COST[q];p=part[q].get(y,0)
        o=((o&p)|(z&~p)) if policy!='fragile' else 0;z&=p
        trace.append([q,list(y),COST[q],z.bit_count(),o.bit_count()])
    v=z|o;selection=names[v.bit_length()-1] if v.bit_count()==1 else None
    return dict(selection=selection,initial_candidates=init,final_candidates=v.bit_count(),query_cost=spent,queries=len(trace),query_evaluations=work,trace=trace)
def run(out):
    start=time.perf_counter();two=codes(2);three=codes(3);expanded=family(two+three);narrow=family(two)
    prep=time.perf_counter()-start
    targets=two+sorted(three,key=lambda c:(hashlib.sha256(('X111:'+c).encode()).digest(),c))[:128]
    records=[];timing=defaultdict(float);known={c:signature(c) for c in targets};narrowset=set(narrow[1]);fixed=RICH+sorted(set(range(len(DOMAIN)))-set(RICH)-{INITIAL},key=lambda i:(COST[i],i))
    for code in targets:
        truth=known[code];uniform=[i for i in range(len(DOMAIN)) if i!=INITIAL];random.Random(int(hashlib.sha256(('X111-order:'+code).encode()).hexdigest()[:16],16)).shuffle(uniform)
        for noise in (False,True):
            def observe(q,k):
                v=truth[q];return (v[0]+1,v[1],v[2]) if noise and k==2 else v
            for b in BUDGETS:
                for pol in POLICIES:
                    st=time.perf_counter()
                    result=solve(pol,b,truth[INITIAL],observe,narrow if pol=='narrow' else expanded,uniform if pol=='uniform' else fixed)
                    timing[pol]+=time.perf_counter()-st
                    selection=result['selection'];outcome='abstain' if selection is None else 'correct' if signature(selection)==truth else 'wrong'
                    records.append(dict(target=code,noisy=noise,budget=b,policy=pol,inside_narrow=truth in narrowset,corruption_seen=noise and result['queries']>=2,outcome=outcome,**result))
    report={'target_codes':len(targets),'target_unique':len(set(known.values())),'expanded_classes':len(expanded[0]),'narrow_classes':len(narrow[0]),'prep_s':prep,'policy_s':dict(timing),'elapsed_s':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    out.mkdir(exist_ok=True,parents=True);(out/'receipt.json').write_text(json.dumps(records,separators=(',',':')));(out/'timing.json').write_text(json.dumps(report,indent=2)+'\n');print(report)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);z=p.parse_args();run(z.out)
