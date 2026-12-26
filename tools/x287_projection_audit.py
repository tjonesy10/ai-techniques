"""Independent unpruned enumeration audit (no implementation imports)."""
import argparse,copy,itertools,json,random
from collections import defaultdict
from pathlib import Path

FAMILIES=('symmetric','sparse','dense','conflict')

def reference(f,k):
    n=8+k%3;u=3 if n<=9 else 2;r=random.Random(28700+100*FAMILIES.index(f)+k)
    w=[r.randint(0,u) for _ in range(n)]
    if f=='symmetric':eq=[[1]*n];q=[1]*n if k%2==0 else [int(i<n//2) for i in range(n)]
    if f=='sparse':eq=[[1,1,1]+[0]*(n-3)];q=[1,0,1]+[0]*(n-3)
    if f=='dense':eq=[[r.randint(-3,3) for i in range(n)] for j in range(2)];q=[r.randint(-3,3) for i in range(n)]
    if f=='conflict':eq=[[1]*n,[1]*n];q=[1]*n
    t=[sum(w[i]*row[i] for i in range(n)) for row in eq]
    if f=='conflict':t[1]+=1
    return dict(id=f'{f}-{k}',family=f,seed=k,n=n,upper=u,rows=eq,target=t,query=q)

def oracle(c):
    feasible=0;qs=set();p=[defaultdict(set),defaultdict(set)]
    # build sparse index lists independently; exhaustive over full assignments
    eq=[[(i,v) for i,v in enumerate(row) if v] for row in c['rows']];target=c['target']
    qcoef=[(i,v) for i,v in enumerate(c['query']) if v]
    for world in itertools.product(range(c['upper']+1),repeat=c['n']):
        if any(sum(world[i]*a for i,a in row)!=t for row,t in zip(eq,target)):continue
        q=sum(world[i]*a for i,a in qcoef);feasible+=1;qs.add(q)
        p[0][str(world[0])].add(q);p[1][str(world[1])].add(q)
    worst=[max([len(v) for v in side.values()] or [0]) for side in p]
    action='CONFLICT' if not feasible else 'ANSWER' if len(qs)==1 else 'ASK_X0' if worst[0]<=worst[1] else 'ASK_X1'
    return dict(worlds=feasible,query=sorted(qs),partitions=[{k:sorted(v) for k,v in side.items()} for side in p],worst=worst,action=action)

def verify(row,want,c):
    assert row['case']==c
    assert set(row['solvers'])=={'dfs','dp','hidden_first'}
    for result in row['solvers'].values():
        assert result['outcome']==want
        m=result['metrics'];assert m['attempts']>=m['retained']>=0 and m['cpu_s']>=0 and m['wall_s']>=0 and m['peak_frontier_or_stack']>=1
        assert m['projection_entries']==len(want['query'])+sum(len(x) for p in want['partitions'] for x in p.values())

def total(rows):
    return {name:{**{key:sum(r['solvers'][name]['metrics'][key] for r in rows) for key in ('attempts','retained','cpu_s','wall_s')},'max_frontier_or_stack':max(r['solvers'][name]['metrics']['peak_frontier_or_stack'] for r in rows),'max_projection_entries':max(r['solvers'][name]['metrics']['projection_entries'] for r in rows)} for name in ('dfs','dp','hidden_first')}

def audit(out):
    report=json.loads((out/'report.json').read_text());rows=report['rows'];expected=[reference(f,k) for f in FAMILIES for k in range(6)]
    assert len(rows)==len(expected)==24
    enumerated=0;first=None
    for row,c in zip(rows,expected,strict=True):
        want=oracle(c);verify(row,want,c);enumerated+=(c['upper']+1)**c['n']
        if first is None:first=want
    totals=total(rows);base=totals['dfs'];gates={}
    for name in ('dp','hidden_first'):
        a=totals[name];gates[name]=dict(exact=True,transition_reduction=5*a['attempts']<=base['attempts'],cpu_speedup=2*a['cpu_s']<=base['cpu_s'])
    controls=0
    for kind in ('count','partition','action','receipt','fixture'):
        bad=copy.deepcopy(rows[0])
        if kind=='count':bad['solvers']['dfs']['outcome']['worlds']+=1
        elif kind=='partition':bad['solvers']['dp']['outcome']['partitions'][0].pop(next(iter(first['partitions'][0])))
        elif kind=='action':bad['solvers']['dp']['outcome']['action']='CONFLICT'
        elif kind=='receipt':del bad['solvers']['hidden_first']
        else:bad['case']['query'][0]+=1
        try:verify(bad,first,expected[0])
        except AssertionError:controls+=1
        else:raise AssertionError(kind)
    result=dict(cases=len(rows),solver_outcomes=3*len(rows),enumerated_assignments=enumerated,totals=totals,families={f:total([r for r in rows if r['case']['family']==f]) for f in FAMILIES},gates=gates,controls=controls)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.output)
