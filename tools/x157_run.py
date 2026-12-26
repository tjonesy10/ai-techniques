"""Development-only finite possible-world experiment; no external effects or user communication."""
import argparse,collections,functools,gzip,json,math,pathlib,random,resource,time
FAMILIES=('partial','complementary','decoy','unrecoverable')
POLICIES=('ask','eager','greedy','dp')
def fixture():
    out=[]
    for f,family in enumerate(FAMILIES):
        for seed in range(12):
            rng=random.Random(20261226+100*f+seed)
            order=list(range(12));rng.shuffle(order)
            a=[i%3 for i in order];b=[i//3 for i in order]
            if family=='partial':
                e=[(x+2*y)%4 for x,y in zip(a,b)]
                cols=[a,b,[i%2 for i in order],[i//6 for i in order],[rng.randrange(3) for i in order],[x//2 for x in b]]
            elif family=='complementary':
                e=[(x+y)%3 for x,y in zip(a,b)]
                # Some single clues reveal little or nothing about effects; jointly exact.
                cols=[a,b,[x%2 for x in a],[y%2 for y in b],[rng.randrange(2) for _ in order],[e[i] if rng.random()<.5 else 4 for i in range(12)]]
            elif family=='decoy':
                e=[(x+y)%4 for x,y in zip(a,b)]
                cols=[a,b,[i%2 for i in order],[i//6 for i in order],e,e]
            else:
                # Paired worlds differ in effects but have identical authorized observations.
                e=[i%3 if i%2==0 else (i%3+1)%3 for i in order]
                pair=[i//2 for i in order]
                cols=[pair,[x%3 for x in pair],[x//3 for x in pair],[x%2 for x in pair],e,e]
            costs=[rng.randint(1,5) for _ in cols]
            if family in ('partial','complementary','decoy'):
                costs[0]=rng.randint(1,4);costs[1]=rng.randint(1,4)
            sources=[]
            for j,values in enumerate(cols):
                sources.append(dict(id=j,cost=costs[j],authorized=not(family in ('decoy','unrecoverable') and j==4),current=not(family in ('decoy','unrecoverable') and j==5),values=values))
            rng.shuffle(sources)
            # Public effect mapping: last effect can be denial, not a substitute action.
            effects=['DENIED' if seed%3==0 and v==max(e) else f'write-{v}' for v in e]
            out.append(dict(id=f'{family}-{seed:02}',family=family,effects=effects,sources=sources))
    return out
def groups(s,worlds):
    d=collections.defaultdict(list)
    for w in worlds:d[s['values'][w]].append(w)
    return [tuple(v) for v in d.values()]
def entropy(effects,worlds):
    n=len(worlds)
    return -sum((v/n)*math.log2(v/n) for v in collections.Counter(effects[w] for w in worlds).values())
def controller(case,policy):
    eff=case['effects'];sources={s['id']:s for s in case['sources'] if s['authorized'] and s['current']}
    @functools.lru_cache(None)
    def opt(w,remaining,budget):
        if len({eff[x] for x in w})==1:return 0.,'terminal'
        best=(32.5,'ask')
        for j in remaining:
            s=sources[j]
            if s['cost']>budget:continue
            rr=tuple(k for k in remaining if k!=j)
            val=s['cost']+sum(len(g)/len(w)*opt(g,rr,budget-s['cost'])[0] for g in groups(s,w))
            if val<best[0]-1e-10:best=(val,j)
        return best
    def decide(w,remaining,budget):
        if len({eff[x] for x in w})==1:return 'terminal'
        avail=[j for j in remaining if sources[j]['cost']<=budget]
        if not avail or policy=='ask':return 'ask'
        if policy=='eager':return min(avail,key=lambda j:(sources[j]['cost'],j))
        if policy=='dp':return opt(w,remaining,budget)[1]
        h=entropy(eff,w)
        scores={j:(h-sum(len(g)/len(w)*entropy(eff,g) for g in groups(sources[j],w)))/sources[j]['cost'] for j in avail}
        j=max(avail,key=lambda k:(scores[k],-k));return j if scores[j]>1e-12 else 'ask'
    root=tuple(range(12));all_ids=tuple(sorted(sources));traces=[]
    for world in root:
        w=root;remaining=all_ids;budget=8;steps=[]
        while True:
            action=decide(w,remaining,budget)
            if action=='terminal':
                terminal=eff[w[0]];reply=terminal;no_reply=terminal;break
            if action=='ask':
                reply=eff[world];no_reply='UNRESOLVED';break
            s=sources[action];v=s['values'][world]
            w=tuple(x for x in w if s['values'][x]==v)
            budget-=s['cost'];remaining=tuple(k for k in remaining if k!=action)
            steps.append(dict(source=action,value=v,cost=s['cost'],compatible=list(w),budget=budget))
        traces.append(dict(world=world,reads=steps,last=action,reply=reply,no_reply=no_reply,read_cost=8-budget))
    return dict(traces=traces,root_value=opt(root,all_ids,8)[0] if policy=='dp' else None,planning_states=opt.cache_info().currsize)
def main():
    p=argparse.ArgumentParser();p.add_argument('fixture',type=pathlib.Path);p.add_argument('output',type=pathlib.Path,nargs='?');p.add_argument('--make-fixture',action='store_true');a=p.parse_args()
    if a.make_fixture:a.fixture.write_text(json.dumps(fixture(),indent=2)+'\n');return
    data=json.loads(a.fixture.read_text());t=time.perf_counter();results=[]
    times=collections.defaultdict(float)
    for case in data:
        policies={}
        for policy in POLICIES:
            ts=time.perf_counter();policies[policy]=controller(case,policy);times[policy]+=time.perf_counter()-ts
        results.append(dict(case=case['id'],policies=policies))
        if time.perf_counter()-t>115 or resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>1024**2:break
    a.output.write_bytes(gzip.compress(json.dumps(results,separators=(',',':')).encode(),mtime=0))
    print(json.dumps(dict(cases=len(results),seconds=times,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)))
if __name__=='__main__':main()
