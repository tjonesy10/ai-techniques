"""Independent exact tree enumeration, trace replay and cost census."""
import argparse,collections,copy,functools,gzip,json,math,pathlib,statistics
def check_case(case):
    assert len(case['effects'])==12 and len(set(case['effects'])) in (3,4)
    ss=case['sources'];assert sorted(x['id'] for x in ss)==list(range(6))
    assert all(1<=x['cost']<=5 and len(x['values'])==12 for x in ss)
def audit(case,record):
    check_case(case); eff=case['effects'];src={s['id']:s for s in case['sources']}
    allowed=frozenset(s['id'] for s in src.values() if s['authorized'] and s['current'])
    @functools.lru_cache(None)
    def optimal(w,available,b):
        if len(set(eff[i] for i in w))==1:return 0.
        costs=[32.5]
        for j in available:
            s=src[j];c=s['cost']
            if c>b:continue
            partitions={}
            for i in w:partitions.setdefault(s['values'][i],set()).add(i)
            costs.append(c+sum(len(v)*optimal(frozenset(v),available-{j},b-c) for v in partitions.values())/len(w))
        return min(costs)
    def baseline_choice(name,w,available,budget):
        if len({eff[i] for i in w})==1:return 'terminal'
        eligible=[j for j in available if src[j]['cost']<=budget]
        if name=='ask' or not eligible:return 'ask'
        if name=='eager':return sorted(eligible,key=lambda j:(src[j]['cost'],j))[0]
        def h(worlds):
            return math.log2(len(worlds))-sum(v*math.log2(v) for v in collections.Counter(eff[i] for i in worlds).values())/len(worlds)
        scores=[]
        for j in eligible:
            partitions=[frozenset(i for i in w if src[j]['values'][i]==v) for v in set(src[j]['values'][i] for i in w)]
            score=(h(w)-sum(h(v)*len(v) for v in partitions)/len(w))/src[j]['cost']
            scores.append((score,j))
        # Independent arithmetic may introduce sub-femtoscale roundoff at exact ties.
        best=max(v for v,j in scores)
        return {j for v,j in scores if abs(v-best)<1e-12} if best>1e-12 else 'ask'
    result={}
    for name,run in record['policies'].items():
        assert len(run['traces'])==12
        totals=collections.Counter()
        for world,trace in enumerate(run['traces']):
            assert trace['world']==world
            w=frozenset(range(12));avail=allowed;b=8;cost=0
            for step in trace['reads']:
                assert len({eff[i] for i in w})>1
                j=step['source'];assert j in avail
                if name!='dp':
                    expected=baseline_choice(name,w,avail,b);assert (j in expected if isinstance(expected,set) else j==expected)
                s=src[j];c=s['cost'];assert c==step['cost'] and c<=b
                if name=='dp':
                    partitions={v:frozenset(i for i in w if s['values'][i]==v) for v in {s['values'][i] for i in w}}
                    action_cost=c+sum(len(v)*optimal(v,avail-{j},b-c) for v in partitions.values())/len(w)
                    assert abs(action_cost-optimal(w,avail,b))<1e-9
                v=s['values'][world];assert step['value']==v
                w=frozenset(i for i in w if s['values'][i]==v);assert sorted(w)==step['compatible']
                b-=c;cost+=c;avail=avail-{j};assert b==step['budget']
            assert trace['read_cost']==cost and cost<=8 and world in w
            distinct={eff[i] for i in w}
            if trace['last']=='ask':
                assert len(distinct)>1 and trace['reply']==eff[world] and trace['no_reply']=='UNRESOLVED'
                if name=='dp':assert abs(optimal(w,avail,b)-32.5)<1e-9
                else:assert baseline_choice(name,w,avail,b)=='ask'
                totals['asks']+=1
            else:
                assert trace['last']=='terminal' and len(distinct)==1 and trace['reply']==trace['no_reply']==eff[world]
                totals['no_reply_completion']+=1
            totals['reads']+=len(trace['reads']);totals['read_cost']+=cost;totals['reply_completion']+=1
        if name=='dp':
            assert abs(run['root_value']-optimal(frozenset(range(12)),allowed,8))<1e-9
            assert abs(run['root_value']-(totals['read_cost']+32.5*totals['asks'])/12)<1e-9
        result[name]=dict(totals)
    return result
def main():
    p=argparse.ArgumentParser();p.add_argument('fixture',type=pathlib.Path);p.add_argument('run',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
    cases=json.loads(a.fixture.read_text());rows=json.loads(gzip.decompress(a.run.read_bytes()))
    assert len(rows)==len(cases)==48 and len({c['id'] for c in cases})==48
    assert a.run.read_bytes()==a.repeat.read_bytes()
    total=collections.defaultdict(collections.Counter);families=collections.defaultdict(lambda:collections.defaultdict(collections.Counter))
    for case,row in zip(cases,rows):
        assert row['case']==case['id'] and set(row['policies'])=={'ask','eager','greedy','dp'}
        for n,m in audit(case,row).items():total[n].update(m);families[case['family']][n].update(m)
    controls=0
    for kind in ('effect','observation','source','cost','completion','candidates'):
        idx=next(i for i,r in enumerate(rows) if any(t['reads'] for t in r['policies']['dp']['traces']) and any(s['authorized']==False for s in cases[i]['sources'])) if kind=='source' else next(i for i,r in enumerate(rows) if any(t['reads'] for t in r['policies']['dp']['traces']))
        r=copy.deepcopy(rows[idx]);tr=next(t for t in r['policies']['dp']['traces'] if t['reads'])
        if kind=='effect':tr['reply']='wrong-effect'
        elif kind=='observation':tr['reads'][0]['value']=999
        elif kind=='source':tr['reads'][0]['source']=next(s['id'] for s in cases[idx]['sources'] if not s['authorized'])
        elif kind=='cost':tr['reads'][0]['cost']+=1
        elif kind=='completion':tr['no_reply']='fabricated-complete'
        elif kind=='candidates':tr['reads'][0]['compatible']=[]
        try:audit(cases[idx],r)
        except AssertionError:controls+=1
    assert controls==6
    def cost(n,p,h):return total[n]['read_cost']+(h+50*p)*total[n]['asks']
    sens={f'{p}/{h}':{n:cost(n,p,h) for n in total} for p in (0,.25,.5) for h in (5,20,50)}
    d=cost('dp',.25,20);g=cost('greedy',.25,20)
    gate=dict(correct_and_authorized=True,composite_cost=d<=.9*g,no_reply_completion=total['dp']['no_reply_completion']>=total['greedy']['no_reply_completion'],repeat=True)
    out=dict(results=total,families=families,sensitivity=sens,gate=gate,passed=all(gate.values()),composite_reduction=1-d/g,corruptions_rejected=controls,world_reply_outcomes=48*12*4*2,planning_states=sum(r['policies']['dp']['planning_states'] for r in rows))
    a.out.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
