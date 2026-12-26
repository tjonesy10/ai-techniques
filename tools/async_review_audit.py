"""Independent Python reducer for X129, with fixed source and simulated-review reconstruction."""
import argparse
import copy
import hashlib
import json
import resource
import time
from collections import Counter,defaultdict
from pathlib import Path
from evidence_review_board_audit import verified_json,source,priorities,hashstr,payload,sql_tables,Reducer,PINS

def uniform(s):
    return int(hashlib.sha256(s.encode()).hexdigest()[:16],16)/2**64
def direction(s):
    return 1+int(hashlib.sha256(s.encode()).hexdigest()[:16],16)%2
def expected_vote(seed,noise,c,s,g,y):
    key=f'{seed}:{c}:{s}'
    if noise=='correlated' and uniform('shared:'+key)<.10:
        return (y+direction('shared-direction:'+key))%3
    if uniform(f'error:{key}:{g}')<(.15 if noise=='independent' else 1/18):
        return (y+direction(f'direction:{key}:{g}'))%3
    return y
def expected_delay(seed,condition,c,s,g):
    return condition=='delayed' and s==1 and uniform(f'delay:{seed}:{c}:{s}:{g}')<.25
def plan(fixture,st,req,pri):
    candidates=[(c,v) for (c,s),v in fixture.items() if s==st and v['available']]
    def rank(x):
        c,v=x;bin_=int(v['q']>=.75)+int(v['q']>=.90);return -pri[f"{v['p']}:{bin_}"],hashstr(f'{c}:{st}')
    candidates.sort(key=rank);cap=len(candidates)//3
    pairs=[(c,g) for c,v in candidates for g in ('A','B')[:req]]
    return pairs[:cap],cap

class Authority:
    def __init__(self):
        self.board=Reducer();self.budgets={};self.tickets={};self.assigned={};self.order=defaultdict(list);self.tallies=Counter()
    def execute(self,eid,e):
        h=payload(e);receipts=self.board.events
        if eid in receipts:
            a,b=receipts[eid];return dict(outcome=b if a==h else 'event-conflict',replay=a==h)
        result=self.apply(e)
        receipts[eid]=(h,result);return dict(outcome=result,replay=False)
    def apply(self,e):
        op=e['op']
        if op in ('observe','request','propose'):return self.board.apply(e)
        if op=='configure':
            s,cap,req=e['stage'],e['cap'],e['required'];assert s not in self.budgets
            self.budgets[s]=[cap,0,req]
            assert self.board.apply({'op':'budget','stage':s,'cap':cap})=='registered'
            return 'configured'
        c,g,s,x,group,ticket=(e[k] for k in ('case','goal','revision','expected','group','ticket'))
        frozen=(c,g,s,x,group)
        now=self.board.now[c];current=(now[0],now[1],now[3],now[-1])==(g,s,x,1)
        if op=='assign':
            assert current and group in ('A','B')[:self.budgets[s][2]]
            if ticket in self.tickets:
                assert tuple(self.tickets[ticket][:5])==frozen;return 'already-assigned'
            if frozen in self.assigned:return 'already-assigned'
            b=self.budgets[s]
            if b[1]==b[0]:return 'dispatch-exhausted'
            b[1]+=1;self.tickets[ticket]=[*frozen,'pending',None];self.assigned[frozen]=ticket;self.order[s].append((c,group))
            return 'assigned'
        assert op=='result'
        t=self.tickets[ticket];assert tuple(t[:5])==frozen
        y=e['verdict']
        if t[5]!='pending':return 'already-completed' if t[6]==y else 'result-conflict'
        t[6]=y;t[5]='resolved' if current else 'stale'
        if not current:return 'stale-result'
        votes=[(row[4],row[6]) for row in self.tickets.values() if row[:4]==list(frozen[:4]) and row[5]=='resolved']
        if len(votes)<self.budgets[s][2]:return 'awaiting-agreement'
        if len({v for _,v in votes})>1:return 'disagreement'
        scope=dict(case=c,goal=g,revision=s,expected=x);review=dict(op='review',**scope,stage=s,verdict=y,reviewer='+'.join(sorted(a for a,v in votes)))
        assert self.board.apply(review)=='reviewed'
        return self.board.apply(dict(op='publish',**scope))
    def tables(self):
        out=self.board.tables();out['tickets']=[[k,*v] for k,v in sorted(self.tickets.items())];out['dispatch_budget']=[[k,*v] for k,v in sorted(self.budgets.items())];return out

def check_record(record,fixture,pri,db=None):
    seed,noise,condition,req=[record[k] for k in ('seed','noise','delay','required')]
    a=Authority();actual=Counter();outcomes=Counter();stages={};seen2=False;observed2=set();events=0
    # Covers each dispatch, each vote and all state and receipt transition effects.
    def stage(s):
        p=a.board.projection();assert p==record['stages'][str(s)]
        m=Counter()
        for row in p:
            c=row[0];f=fixture[c,s]
            assert row[:7]==[c,f['g'],s,f['claim'],f['expected'],f['expected'] if f['available'] else f['observed'],int(f['available'])]
            m[row[-1]]+=1
            if row[-1]=='published':
                assert row[6]==1 and row[7]==row[8] in (0,1)
                good=row[8]==f['y'];m['correct']+=good;m['wrong']+=not good;m['false_nei']+=f['y']==2
        assert dict(m)==record['metrics'][str(s)]
        stages[str(s)]=dict(m)
    for eid,e,want in record['trace']:
        op=e['op']
        if op=='observe' and e['revision']==2 and not seen2:stage(1);seen2=True
        if op not in ('configure',):
            c,s=e['case'],e['revision'];f=fixture[c,s]
            assert e['goal']==f['g'] and e['expected']==f['expected']
            if op=='observe':
                assert e['claim']==f['claim'] and (e['observed']==f['observed'] or f['recover'] and e['observed']==f['expected'])
                if s==2:observed2.add(c)
            if op=='propose':assert (e['verdict'],e['confidence'],e['model'],e['receipt'])==(f['p'],f['q'],PINS['model'],PINS['scores'])
            if op=='assign':assert f['available']
            if op=='result' and e['ticket'] in a.tickets and a.tickets[e['ticket']][5]=='pending':
                guess=expected_vote(seed,noise,c,s,e['group'],f['y'])
                assert e['verdict']==guess
                delayed=expected_delay(seed,condition,c,s,e['group'])
                assert (s==1 and seen2)==delayed
                if delayed:assert len(observed2)==len(fixture)//2
                actual['delivered']+=1
        else:
            _,cap=plan(fixture,e['stage'],req,pri);assert e['cap']==cap and e['required']==req
        result=a.execute(eid,e);assert result==want
        events+=1
        if result['replay']:outcomes['replayed']+=1;continue
        label=result['outcome'];outcomes[label]+=1
        if label=='assigned':
            c,s=e['case'],e['revision'];f=fixture[c,s];actual['tickets']+=1
            actual['errors']+=expected_vote(seed,noise,c,s,e['group'],f['y'])!=f['y']
            if expected_delay(seed,condition,c,s,e['group']):actual['delayed']+=1
        if label=='stale-result':actual['stale']+=1
    stage(2)
    assert a.tables()==record['tables']
    if db is not None:assert sql_tables(db,a.tables())==a.tables()
    for s in (1,2):
        chosen,cap=plan(fixture,s,req,pri);assert a.order[s]==chosen and a.budgets[s]==[cap,cap,req]
    assert len(a.tickets)==156 and actual['tickets']==actual['delivered']==156 and actual['stale']==actual['delayed']
    assert outcomes['dispatch-exhausted']==2 and outcomes['result-conflict']==156 and outcomes['already-completed']==156 and outcomes['already-assigned']==156
    for (c,g,s),(x,y) in a.board.pub.items():
        f=fixture[c,s];assert f['available'] and f['expected']==x and f['g']==g
        t=[v for v in a.tickets.values() if v[:4]==[c,g,s,x] and v[5]=='resolved']
        assert len(t)==req and {v[6] for v in t}=={y}
    for k in ('tickets','errors','delivered','delayed','stale'):assert actual[k]==record['outcomes'].get(k,0)
    assert len(a.board.pub)==sum(v.get('published',0) for v in stages.values())
    return {'events':events,'tickets':actual['tickets'],'errors':actual['errors'],'delayed':actual['delayed'],'stale':actual['stale'],'stages':stages,'outcomes':dict(outcomes),'correct':sum(v.get('correct',0) for v in stages.values()),'wrong':sum(v.get('wrong',0) for v in stages.values()),'false_nei':sum(v.get('false_nei',0) for v in stages.values())}
def crashes(out,repeat):
    raw=(out/'crashes.json').read_bytes();assert raw==(repeat/'crashes.json').read_bytes();rows=json.loads(raw);assert len(rows)==12
    for r in rows:
        op,point,n=r['op'],r['fault'],r['n'];b=r['before'];f=r['final']
        assert r['exit']==(73 if point=='before' else 74)
        assert r['first']['replay']==(point=='after') and r['again']['replay']
        assert r['first']['outcome']==r['again']['outcome']==('assigned' if op=='assign' else 'published')
        assert len(f['tickets'])==2 and f['dispatch_budget']==[[1,2,2,2]]
        assert len(f['publications'])==int(op=='result')
        assert len(b['tickets'])==1+int(op=='result' or point=='after')
        assert b['dispatch_budget'][0][2]==len(b['tickets'])
        assert len(b['publications'])==int(op=='result' and point=='after')
        for root in (out,repeat):assert sql_tables(root/f'crash-{op}-{point}-{n}.db',f)==f
    return len(rows)
def audit(prep,scores,out,repeat):
    st=time.perf_counter();p=verified_json(prep,'prepared');s=verified_json(scores,'scores');f=source(p,s);pri=priorities(s['fp32']['rows']['cal'])
    results={};acc=defaultdict(Counter);sample=None
    for seed in range(8):
        for noise in ('independent','correlated'):
            for condition in ('timely','delayed'):
                for req in (1,2):
                    name=f'{seed}-{noise}-{condition}-{req}';path=out/(name+'.json')
                    raw=path.read_bytes();assert raw==(repeat/path.name).read_bytes()
                    record=json.loads(raw);assert (record['seed'],record['noise'],record['delay'],record['required'])==(seed,noise,condition,req)
                    result=check_record(record,f,pri,out/(name+'.db'));assert sql_tables(repeat/(name+'.db'),record['tables'])==record['tables']
                    results[name]=result
                    a=acc[f'{noise}-{condition}-{req}']
                    for k in ('tickets','errors','delayed','stale','correct','wrong','false_nei','events'):a[k]+=result[k]
                    for k in ('disagreement','awaiting-agreement','insufficient'):a[k]+=result['outcomes'].get(k,0)
                    if (seed,noise,condition,req)==(0,'independent','delayed',2):sample=record
    def check(name,mod):
        b=copy.deepcopy(sample);mod(b)
        try:check_record(b,f,pri)
        except AssertionError:return True
        return False
    controls={
        'ticket-scope':check('scope',lambda b:next(e for _,e,z in b['trace'] if e['op']=='assign').__setitem__('expected','x')),
        'duplicate-charge':check('charge',lambda b:b['tables']['dispatch_budget'][0].__setitem__(2,999)),
        'wrong-vote':check('vote',lambda b:next(e for _,e,z in b['trace'] if e['op']=='result').__setitem__('verdict',99)),
        'stale-release':check('stale',lambda b:next(z for _,e,z in b['trace'] if z['outcome']=='stale-result').__setitem__('outcome','published')),
        'publication-value':check('pub',lambda b:b['tables']['publications'][0].__setitem__(-1,99)),
        'agreement':check('agreement',lambda b:next(z for _,e,z in b['trace'] if z['outcome']=='disagreement').__setitem__('outcome','published'))}
    assert all(controls.values());n=crashes(out,repeat)
    a,b=acc['independent-timely-1'],acc['independent-timely-2']
    frac=lambda c:c['wrong']/(c['correct']+c['wrong'])
    gates={'authority':True,'exact_dispatch':True,'exact_repeat':True,'crashes':n==12,'independent_wrong_fraction':frac(b)<=.5*frac(a),'independent_correct_yield':b['correct']>=.5*a['correct']}
    summary={'strata':dict(acc),'arms':results,'gates':gates,'corruptions':controls,'crashes':n,'timing':json.loads((out/'timing.json').read_text()),'repeat_timing':json.loads((repeat/'timing.json').read_text()),'audit_s':time.perf_counter()-st,'audit_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
    print(json.dumps({'strata':dict(acc),'gates':gates,'crashes':n,'audit_s':summary['audit_s']},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('prep',type=Path);p.add_argument('scores',type=Path);p.add_argument('out',type=Path);p.add_argument('repeat',type=Path);z=p.parse_args();audit(z.prep,z.scores,z.out,z.repeat)
