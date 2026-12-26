"""Independent recursive replay of typed versioned support worlds."""
import argparse,copy,json,random
from collections import defaultdict
from pathlib import Path
from functools import lru_cache

KINDS=('chain','sparse_tree','fanout','multi_support');SIZES=(64,128,256)
def reference(kind,n,seed):
    r=random.Random(29000+1000*KINDS.index(kind)+100*SIZES.index(n)+seed);nodes=[]
    for k in range(n):
        if k<8:p=[];v=k%2
        else:
            if kind=='chain':ps=[k-1]
            elif kind=='sparse_tree':ps=sorted(r.sample(list(range(k)),2))
            elif kind=='fanout':ps=[r.randrange(6),r.randrange(6,8)]
            else:
                vals=sorted({x['value'] for x in nodes});pool={x:[i for i,y in enumerate(nodes) if y['value']==x] for x in vals}
                ps=sorted(r.sample(pool[r.choice([x for x in vals if len(pool[x])>=2])],2))
            p=[[[i,0]] for i in ps] if kind=='multi_support' else [[[i,0] for i in ps]]
            v=nodes[ps[0]]['value'] if kind=='multi_support' else sum(nodes[i]['value'] for i in ps)
        nodes.append(dict(key=k,version=0,value=v,support=p))
    ev=[]
    for i in range(6):
        reach={i}
        for x in nodes[i+1:]:
            if any(k in reach for p in x['support'] for k,v in p):reach.add(x['key'])
        ds=sorted(reach-{i});k=ds[(seed+i)%len(ds)] if ds else 8+(seed+i)%(n-8)
        ev.extend([dict(action='assert',key=i,value=nodes[i]['value']+i%2),dict(action='assert',key=k,value=nodes[k]['value']+1),dict(action='select',key=i,version=0)])
    return dict(id=f'{kind}-{n}-{seed}',kind=kind,n=n,seed=seed,nodes=nodes,events=ev)

def oracle(c,value=False):
    n=c['n'];hist=[[] for _ in range(n)];selected=[0]*n
    for k,node in enumerate(c['nodes']):
        assert node['key']==k and node['version']==0
        for p in node['support']:
            assert p and all(0<=a<k and b==0 for a,b in p)
            assert sum(c['nodes'][a]['value'] for a,b in p)==node['value']
        hist[k].append(node)
    result=[]
    for e in c['events']:
        k=e['key'];assert 0<=k<n
        if e['action']=='assert':
            v=len(hist[k]);hist[k].append(dict(key=k,version=v,value=e['value'],support=[]));selected[k]=v
        else:
            assert e['action']=='select' and 0<=e['version']<len(hist[k]);selected[k]=e['version']
        @lru_cache(None)
        def live(k):
            node=hist[k][selected[k]]
            if not node['support']:return True
            for support in node['support']:
                if all(live(p) and (hist[p][selected[p]]['value']==hist[p][v]['value'] if value else selected[p]==v) for p,v in support):return True
            return False
        # Ascending calls keep recursion bounded without relying on candidate propagation.
        result.append([[k,selected[k],hist[k][selected[k]]['value']] for k in range(n) if live(k)])
    return result

def verify(row,case,exact,loose):
    assert row['case']==case and set(row['arms'])=={'full','incremental','value'}
    for mode,m in row['arms'].items():
        assert m['receipts']==(loose if mode=='value' else exact)
        assert m['nodes']==case['n']+sum(e['action']=='assert' for e in case['events'])
        assert m['visits']>=case['n'] and m['cpu_s']>=0 and m['wall_s']>=0

def totals(rows):
    result={}
    for mode in ('full','incremental','value'):
        m=[r['arms'][mode] for r in rows]
        z={x:sum(r[x] for r in m) for x in ('visits','cpu_s','wall_s','nodes')}
        z.update(wrong_states=0,unjustified_active=0,missing_valid=0)
        for r in rows:
            for got,want in zip(r['arms'][mode]['receipts'],r['arms']['full']['receipts']):
                a={tuple(x) for x in got};b={tuple(x) for x in want}
                z['wrong_states']+=a!=b;z['unjustified_active']+=len(a-b);z['missing_valid']+=len(b-a)
        result[mode]=z
    return result

def audit(out):
    report=json.loads((out/'report.json').read_text());rows=report['rows'];assert report['candidate_controls']=={m:['key','old_version','self','forward'] for m in ('full','incremental','value')};cases=[reference(k,n,s) for k in KINDS for n in SIZES for s in range(3)];assert len(rows)==len(cases)==36
    for row,c in zip(rows,cases):
        a=oracle(c);b=oracle(c,True);verify(row,c,a,b)
    t=totals(rows);gates=dict(exact=t['incremental']['wrong_states']==0,visits=t['incremental']['visits']*2<=t['full']['visits'],cpu=t['incremental']['cpu_s']*1.25<=t['full']['cpu_s'])
    first=rows[0];c=cases[0];a=oracle(c);b=oracle(c,True);controls=0
    for kind in ('receipt','value','version','missing','fixture'):
        bad=copy.deepcopy(first)
        if kind=='receipt':bad['arms']['full']['receipts'].pop()
        elif kind=='value':bad['arms']['incremental']['receipts'][0][0][2]+=1
        elif kind=='version':bad['arms']['value']['receipts'][0][0][1]+=100
        elif kind=='missing':bad['arms']['incremental']['receipts'][0].pop()
        else:bad['case']['events'][0]['value']+=7
        try:verify(bad,c,a,b)
        except AssertionError:controls+=1
        else:raise AssertionError(kind)
    # Malformed external commands and cyclic sources rejected separately by oracle.
    for kind in ('key','old_version','self','forward'):
        bad=copy.deepcopy(c)
        if kind=='key':bad['events'][0]['key']=c['n']
        elif kind=='old_version':bad['events'][0]=dict(action='select',key=0,version=999)
        elif kind=='self':bad['nodes'][8]['support']=[[[8,0]]]
        else:bad['nodes'][8]['support']=[[[9,0]]]
        try:oracle(bad)
        except AssertionError:controls+=1
        else:raise AssertionError(kind)
    result=dict(worlds=len(rows),events=len(rows)*18,policy_outcomes=len(rows)*18*3,totals=t,by_kind={k:totals([r for r in rows if r['case']['kind']==k]) for k in KINDS},by_size={n:totals([r for r in rows if r['case']['n']==n]) for n in SIZES},gates=gates,gate=all(gates.values()),controls=controls,candidate_controls=12)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.output)
