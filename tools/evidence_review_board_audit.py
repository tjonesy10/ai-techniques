"""Independent immutable-event reducer, source/priority reconstruction and SQLite audit."""
import argparse
import copy
import hashlib
import json
import resource
import sqlite3
import time
from collections import Counter, defaultdict
from pathlib import Path

PINS={'prepared':'bb2e0386890b21f51f15cdfc81d847755ccef8407ad0acdea30c9ca4514241ad','scores':'f3e572204a30c5ee28fa81778ef15ac0bf1607e284ba2192a37eb66640e1896c','model':'807d33fffefd95ad60e2a91f54eed50a92aa53c077945a6842bb587a49a3fdf3'}
LAB={'REFUTES':0,'SUPPORTS':1,'NOT ENOUGH INFO':2}
def hashstr(s):return hashlib.sha256(s.encode('utf8')).hexdigest()
def payload(e):return hashstr(json.dumps(e,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False))
def verified_json(path,key):
    content=path.read_bytes();assert hashlib.sha256(content).hexdigest()==PINS[key]
    return json.loads(content)
def source(prep,score):
    rows={}
    for p in prep['groups']['test']:
        if p[0]['family']=='availability-control':continue
        identity=[p[0][k] for k in ('page','case_id','claim')]
        c=hashstr(json.dumps(identity,separators=(',',':'),ensure_ascii=False))
        for i,r in enumerate(p):
            assert hashstr(r['evidence'])==r['expected_hash']
            rows[c,i]=r
    scores={(r['id'],r['i']):r for r in score['fp32']['rows']['test'] if r['availability']=='verified'}
    assert rows.keys()==scores.keys()
    grouped=defaultdict(list)
    for (c,i),r in rows.items():
        result=scores[c,i];assert LAB[r['label']]==result['true'] and r['expected_hash']==result['expected_hash']
        grouped[c].append((hashstr(c+r['expected_hash']),r,result))
    stages={}
    for c,bank in grouped.items():
        bank.sort(key=lambda x:x[0])
        for stage in (1,2):
            _,r,m=bank[(stage-1)%len(bank)]
            fault=int(hashstr(f'{c}:{stage}'),16)%8
            expected=r['expected_hash']
            observed=expected if fault>=4 else None if fault%2==0 else hashstr(r['evidence']+'!')
            g=2 if stage==2 and int(c,16)%4==0 else 1
            stages[c,stage]={'claim':hashstr(r['claim']),'expected':expected,'observed':observed,'g':g,'available':fault not in (2,3),'recover':fault in (0,1),'y':m['true'],'p':m['pred'],'q':m['confidence']}
    return stages
def priorities(cal):
    # Separate count-by-filter calculation, not candidate bucket aggregation.
    out={}
    for pred in range(3):
        rows=[r for r in cal if r['pred']==pred]
        for i,(low,high) in enumerate([(0,.75),(.75,.9),(.9,1.0000001)]):
            subset=[r for r in rows if low<=r['confidence']<high]
            if len(subset)<10:subset=rows
            out[f'{pred}:{i}']=(1+sum(r['true'] in (0,1) for r in subset))/(2+len(subset))
    return out
def selected(fixture,stage,policy,pri):
    candidates=[(c,v) for (c,s),v in fixture.items() if s==stage and v['available']]
    def order(cv):
        c,v=cv;tie=hashstr(f'{c}:{stage}')
        if policy=='hash':return (0,tie)
        bin_=sum(v['q']>=t for t in (.75,.90))
        return (-pri[f"{v['p']}:{bin_}"],tie)
    return [c for c,v in sorted(candidates,key=order)[:len(candidates)//3]]
class Reducer:
    def __init__(self):
        self.now={};self.history={};self.request={};self.proposal={};self.review={};self.pub={};self.budget={};self.events={}
    def execute(self,eid,e):
        h=payload(e)
        if eid in self.events:
            eh,out=self.events[eid]
            return dict(outcome=out if eh==h else 'event-conflict',replay=eh==h)
        out=self.apply(e)
        self.events[eid]=(h,out)
        return dict(outcome=out,replay=False)
    def apply(self,e):
        op=e['op']
        if op=='budget':
            stage=e['stage'];assert stage not in self.budget
            self.budget[stage]=[e['cap'],0];return 'registered'
        case,g,r,x=e['case'],e['goal'],e['revision'],e['expected'];key=(case,g,r)
        if op=='observe':
            old=self.now.get(case)
            if old is not None:
                assert (g,r)>=(old[0],old[1])
                if (g,r)==(old[0],old[1]):assert old[5]==0 and e['observed']==x
            row=(g,r,e['claim'],x,e['observed'],int(e['observed']==x))
            self.now[case]=row;self.history[key]=row[2:]
            return 'observed-verified' if row[-1] else 'observed-unavailable'
        cur=self.now[case]
        if (g,r)!=cur[:2]:return 'stale'
        if x!=cur[3]:return 'scope-conflict'
        if op=='request':
            if cur[-1]:return 'not-needed'
            if key in self.request:return 'already-requested'
            self.request[key]=(x,);return 'requested'
        if not cur[-1]:return 'unavailable'
        if op=='propose':
            assert key not in self.proposal
            self.proposal[key]=(x,e['model'],e['receipt'],e['verdict'],e['confidence']);return 'proposed'
        if op=='review':
            val=(x,e['stage'],e['verdict'],e['reviewer'])
            if key in self.review:
                assert self.review[key]==val;return 'already-reviewed'
            b=self.budget[e['stage']]
            if b[1]>=b[0]:return 'budget-exhausted'
            b[1]+=1;self.review[key]=val;return 'reviewed'
        assert op=='publish'
        if key not in self.review:return 'unreviewed'
        y=self.review[key][2]
        if y==2:return 'insufficient'
        if key in self.pub:return 'already-published'
        self.pub[key]=(x,y);return 'published'
    def projection(self):
        out=[]
        for case,row in sorted(self.now.items()):
            key=(case,*row[:2]);rv=self.review.get(key);pv=self.pub.get(key);y=None if rv is None else rv[2];p=None if pv is None else pv[1]
            state=('unavailable' if row[-1]==0 else 'published' if p is not None else 'insufficient' if y==2 else 'unreviewed' if y is None else 'reviewed')
            out.append([case,*row,y,p,state])
        return out
    def tables(self):
        out={'cases':[[c,*r] for c,r in sorted(self.now.items())]}
        for table,bank in [('snapshots',self.history),('requests',self.request),('proposals',self.proposal),('reviews',self.review),('publications',self.pub)]:
            out[table]=[[*k,*v] for k,v in sorted(bank.items())]
        out['stages']=[[k,*v] for k,v in sorted(self.budget.items())]
        out['receipts']=[[k,*v] for k,v in sorted(self.events.items())]
        return out
def metrics(project,fixture,stage):
    out=Counter()
    for row in project:
        c=row[0];f=fixture[c,stage];assert row[1:5]==[f['g'],stage,f['claim'],f['expected']]
        assert row[6]==f['available'];assert row[5]==(f['expected'] if f['available'] else f['observed'])
        out['cases']+=1;out['available']+=f['available'];out[row[-1]]+=1
        if row[-1]=='published':
            good=row[8]==f['y']!=2;out['correct_release']+=good;out['wrong_release']+=not good
        if f['available'] and f['p']!=2:
            good=f['p']==f['y'];out['forced_releases']+=1;out['forced_correct']+=good;out['forced_wrong']+=not good;out['forced_nei']+=f['y']==2
    return dict(out)
def inspect_policy(record,fixture,policy,pri):
    model=Reducer();t=Counter();current_stage=1;stage_summary={};accepted=defaultdict(list)
    def finalize(stage):
        observed=record['stages'][str(stage)]
        p=model.projection();assert p==observed['projection']
        expected_sel=selected(fixture,stage,policy,pri)
        assert expected_sel==observed['selection']==accepted[stage]
        assert observed['cap']==len(expected_sel)==model.budget[stage][0]==model.budget[stage][1]
        m=metrics(p,fixture,stage);assert observed['metrics']==m
        stage_summary[str(stage)]=m
    for eid,e,want in record['events']:
        if e['op']=='observe' and e['revision']==2 and current_stage==1:
            finalize(1);current_stage=2
        if e['op']=='budget':
            stage=e['stage'];n=sum(v['available'] for (c,s),v in fixture.items() if s==stage)
            assert e['cap']==n//3
        elif eid not in model.events:
            f=fixture[e['case'],e['revision']]
            assert (e['goal'],e['expected'])==(f['g'],f['expected'])
            if e['op']=='observe':
                assert e['claim']==f['claim'] and (e['observed']==f['observed'] or f['recover'] and e['observed']==f['expected'])
            elif e['op']=='propose':
                assert (e['model'],e['receipt'],e['verdict'],e['confidence'])==(PINS['model'],PINS['scores'],f['p'],f['q'])
            elif e['op']=='review':
                assert (e['stage'],e['verdict'],e['reviewer'])==(e['revision'],f['y'],'annotation-oracle')
        got=model.execute(eid,e);assert got==want
        if not got['replay']:t[got['outcome']]+=1
        t['replayed_receipts']+=got['replay']
        if got=={'outcome':'reviewed','replay':False}:accepted[e['revision']].append(e['case'])
    finalize(2)
    assert record['tables']==model.tables()
    assert t['stale']==2*sum(s==1 for c,s in fixture)
    assert t['event-conflict']==2 and t['budget-exhausted']==2
    assert t['observed-unavailable']==sum(not v['available'] or v['recover'] for v in fixture.values())
    assert t['observed-verified']==sum(v['available'] for v in fixture.values())
    unavailable={k for k,v in fixture.items() if not v['available']}
    assert {(c,r) for c,g,r in model.request}==unavailable
    assert t['requested']==len(unavailable)
    assert len(model.proposal)==sum(v['available'] for v in fixture.values())
    assert sum(v[0] for v in model.budget.values())==len(model.review)
    for (c,g,r),(expected,y) in model.pub.items():
        f=fixture[c,r]
        assert f['available'] and f['g']==g and expected==f['expected'] and y==f['y'] and y!=2
        assert model.review[c,g,r][2]==y
    assert len(model.pub)==sum(v.get('correct_release',0) for v in stage_summary.values())
    return {'events':len(record['events']),'outcomes':dict(t),'stages':stage_summary,'requests':len(model.request),'historical_publications':len(model.pub),'review_credits':len(model.review),'tables':model.tables()}
def sql_tables(path,spec):
    with sqlite3.connect(path) as db:
        assert db.execute('PRAGMA integrity_check').fetchone()==('ok',)
        out={}
        for t in spec:
            columns=db.execute(f'PRAGMA table_info({t})').fetchall()
            out[t]=[list(r) for r in db.execute(f'SELECT * FROM {t} ORDER BY '+','.join(str(i+1) for i in range(len(columns))))]
        return out
def audit_crashes(crashes,out):
    assert len(crashes)==12
    for r in crashes:
        op,point,n=r['op'],r['fault'],r['n'];assert r['exit']==(73 if point=='before' else 74)
        pre,post=r['before'],r['final'];assert len(post['reviews'])==1 and post['stages']==[[1,1,1]]
        assert len(post['publications'])==(op=='publish')
        assert r['first']['replay']==(point=='after') and r['again']['replay']
        assert r['first']['outcome']==r['again']['outcome']==('reviewed' if op=='review' else 'published')
        assert any(e[0]=='step' for e in pre['receipts'])==(point=='after')
        assert len(pre['reviews'])==int(op=='publish' or point=='after')
        assert len(pre['publications'])==int(op=='publish' and point=='after')
        assert pre['stages']==[[1,1,int(op=='publish' or point=='after')]]
        assert sql_tables(out/f'crash-{op}-{point}-{n}.db',post)==post
    return len(crashes)
def audit(prep_path,score_path,out,repeat):
    start=time.perf_counter();prep=verified_json(prep_path,'prepared');score=verified_json(score_path,'scores')
    f=source(prep,score);pri=priorities(score['fp32']['rows']['cal'])
    receipt=json.loads((out/'receipt.json').read_text());assert receipt['priority']==pri
    assert (out/'receipt.json').read_bytes()==(repeat/'receipt.json').read_bytes()
    result={}
    for policy in ('hash','rank'):
        result[policy]=inspect_policy(receipt['policies'][policy],f,policy,pri)
        assert result[policy]['tables']==sql_tables(out/f'{policy}.db',result[policy]['tables'])==sql_tables(repeat/f'{policy}.db',result[policy]['tables'])
        del result[policy]['tables']
    crashes=audit_crashes(receipt['crashes'],out);assert audit_crashes(receipt['crashes'],repeat)==crashes
    controls={}
    def check(name,mod):
        bad=copy.deepcopy(receipt['policies']['hash']);mod(bad)
        try:inspect_policy(bad,f,'hash',pri)
        except AssertionError:controls[name]=True
        else:controls[name]=False
    check('state',lambda b:b['stages']['2']['projection'][0].__setitem__(8,99))
    check('review-scope',lambda b:next(e for _,e,z in b['events'] if z['outcome']=='reviewed' and not z['replay']).__setitem__('expected','0'*64))
    check('model-authority',lambda b:next(z for _,e,z in b['events'] if z['outcome']=='unreviewed').__setitem__('outcome','published'))
    check('budget',lambda b:b['tables']['stages'][0].__setitem__(2,999))
    check('availability',lambda b:next(row for row in b['stages']['2']['projection'] if row[-1]=='unavailable').__setitem__(6,1))
    check('duplicate-effect',lambda b:b['tables']['publications'].append(b['tables']['publications'][0]))
    assert all(controls.values())
    a,b=[result[k]['historical_publications'] for k in ('hash','rank')]
    gates={'authority':True,'requests':True,'budget':True,'projection':True,'crashes':crashes==12,'rank_yield':b>=1.05*a}
    summary={'cases':len(f)//2,'scope_count':len(f),'priority':pri,'policies':result,'crash_checks':crashes,'controls':controls,'gates':gates,'timing':json.loads((out/'timing.json').read_text()),'repeat_timing':json.loads((repeat/'timing.json').read_text()),'audit_s':time.perf_counter()-start,'audit_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('prepared',type=Path);p.add_argument('scores',type=Path);p.add_argument('out',type=Path);p.add_argument('repeat',type=Path);z=p.parse_args();audit(z.prepared,z.scores,z.out,z.repeat)
