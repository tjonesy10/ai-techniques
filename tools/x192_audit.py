"""Independent state replay of the budgeted clarification experiment."""
import argparse, collections, copy, gzip, hashlib, itertools, json, pathlib, resource, time
from fractions import Fraction
from .x190_audit import infer_target, adapt
from .x189_audit import audit
from .x191_audit import calibrated
from .x178_audit import number

def verify(rec, source, row, candidates, gold, gate):
    op=row['op'];events=rec['events'];cap=rec['cap']
    assert len(events)==rec['units']<=cap
    scores={p:max(1,round(v*10**12)) for p,v in zip(candidates,row['boost'],strict=True)}
    possible=set(candidates);confirmed={};asked=set();release=None
    if not gate or not possible:
        assert not events
        status='not-gated' if not gate else 'no-pairs'
    else:
        expected_scope=gold is not None and gold[1]==op
        assert events and events[0]==[-1,None,expected_scope]
        status='scope-hold'
        if expected_scope:
            status=None
            for step,(role,raw_coord,response) in enumerate(events[1:]):
                assert status is None and possible and role in (0,1) and role not in confirmed
                coord=tuple(raw_coord)
                assert (role,coord) not in asked
                unconfirmed=[i for i in (0,1) if i not in confirmed]
                questions={(i,p[i]) for p in possible for i in unconfirmed}
                assert (role,coord) in questions
                if rec['policy']=='ranked':
                    p=sorted(possible,key=lambda p:(-scores[p],p))[0]
                    desired=unconfirmed[0],p[unconfirmed[0]]
                else:
                    total=sum(scores[p] for p in possible)
                    ranks=[]
                    for question in questions:
                        a,b=question;yes=sum(scores[p] for p in possible if p[a]==b)
                        rank=(-yes,question) if rec['policy']=='marginal' else (-min(yes,total-yes),-yes,question)
                        ranks.append((rank,question))
                    desired=sorted(ranks)[0][1]
                assert desired==(role,coord)
                want=gold[0][role]==coord
                if rec['noisy'] and step==0 and hashlib.sha256(source['id'].encode()).digest()[0]<32:
                    want=not want
                assert type(response) is bool and response==want
                asked.add((role,coord));possible={p for p in possible if (p[role]==coord)==response}
                if response:confirmed[role]=coord
                if not possible:status='exhausted'
                elif len(confirmed)==2:
                    assert len(possible)==1
                    pair=next(iter(possible));assert pair==(confirmed[0],confirmed[1])
                    a,b=[number(source['table'][i][j]) for i,j in pair]
                    release={'op':op,'coords':[list(c) for c in pair],'value':str(a-b if op=='-' else a/b)}
                    status='released'
            if status is None:
                assert len(events)==cap
                status='budget-hold'
        else:assert len(events)==1
    assert rec['status']==status and rec['release']==release
    exact=release is not None and gold is not None and tuple(map(tuple,release['coords']))==gold[0] and release['op']==gold[1]
    if exact:
        a,b=gold[2];assert Fraction(release['value'])==(a-b if op=='-' else a/b)
    return exact,release is not None

def main():
    p=argparse.ArgumentParser();p.add_argument('finqa',type=pathlib.Path);p.add_argument('ranking',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());results=json.loads(raw)
    raw_rank=gzip.decompress((a.ranking/'receipts.json.gz').read_bytes());source=json.loads((a.finqa/'test.json').read_text());ranks=json.loads(raw_rank)
    cal=json.loads((a.ranking/'calibration.json').read_text());assert len(results)==len(source)==len(ranks)==1147
    assert len({q['id'] for q in source})==len(source)
    expected_arms=set(itertools.product(('fixed','loose'),(3,5,6,8,12),('ranked','marginal','balanced'),(False,)))|{('fixed',6,p,True) for p in ('ranked','marginal','balanced')}
    counts=collections.defaultdict(collections.Counter);census=collections.Counter();bounds=collections.Counter();corruptions=0;events=0
    for q,row,res in zip(source,ranks,results,strict=True):
        assert res['id']==q['id']==row['id']
        gold,reason=infer_target(q,adapt(q['table']));census[reason]+=1
        check=dict(row,actual={k:v for k,v in row['actual'].items() if k!='calibrated'})
        coords,top,op,gate,forced,actual,items,pairs=audit({'id':q['id'],'question':q['qa']['question']},adapt(q['table']),check)
        assert row['actual']['calibrated']==calibrated(row,cal['thresholds'])
        candidates=[(coords[i],coords[j]) for i,j in pairs]
        loose=sorted(row['probs'],key=lambda o:(-row['probs'][o],o))[0]!='OTHER'
        if gold is not None and gold[1]==op and gold[0] in candidates:
            bounds.update(all=1,fixed=int(gate),loose=int(loose))
        assert len(res['results'])==len(expected_arms)
        seen=set()
        for rec in res['results']:
            arm=(rec['scope'],rec['cap'],rec['policy'],rec['noisy']);assert arm in expected_arms and arm not in seen;seen.add(arm)
            gated=gate if rec['scope']=='fixed' else loose
            exact,released=verify(rec,q,row,candidates,gold,gated)
            d=counts[arm];d.update(n=1,eligible=int(gold is not None),released=int(released),exact=int(exact),wrong=int(released and not exact),units=rec['units'],other_units=rec['units'] if gold is None else 0,eligible_units=rec['units'] if gold is not None else 0,other_released=int(released and gold is None),**{'status_'+rec['status']:1})
            events+=rec['units']
            if not rec['noisy']:assert not released or exact
            if not corruptions and released and exact and rec['cap']>=6 and not rec['noisy']:
                for i in range(6):
                    bad=copy.deepcopy(rec)
                    if i==0:bad['events'][0][2]=False
                    elif i==1:bad['events'][1][1]=[-1,-1]
                    elif i==2:bad['events'][2]=copy.deepcopy(bad['events'][1])
                    elif i==3:bad['events'][1][2]=not bad['events'][1][2]
                    elif i==4:bad['cap']=bad['units']-1
                    else:bad['release']['value']='-99999999999'
                    try:verify(bad,q,row,candidates,gold,gated)
                    except AssertionError:corruptions+=1
                    else:raise AssertionError('corruption passed')
    assert corruptions==6 and census['eligible']==63
    metrics={}
    for arm,d in sorted(counts.items()):
        metrics['/'.join(map(str,arm))]={**d,'eligible_coverage':d['exact']/d['eligible'],'precision':d['exact']/d['released'] if d['released'] else None,'units_per_exact':d['units']/d['exact'] if d['exact'] else None}
    r=metrics['fixed/6/ranked/False'];m=metrics['fixed/6/marginal/False']
    gates={'gain':m['eligible_coverage']-r['eligible_coverage']>=.05,'efficiency':m['units_per_exact'] is not None and r['units_per_exact'] is not None and m['units_per_exact']<=r['units_per_exact'],'perfect_integrity':all(d['wrong']==0 for k,d in metrics.items() if k.endswith('False')),'controls':corruptions==6}
    result={'metrics':metrics,'census':dict(census),'candidate_availability':dict(bounds),'events_checked':events,'policy_receipts':len(results)*len(expected_arms),'corruptions_rejected':corruptions,'repeat_exact':True,'receipt_sha256':hashlib.sha256(raw).hexdigest(),'rank_sha256':hashlib.sha256(raw_rank).hexdigest(),'audit_s':time.perf_counter()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'gates':gates,'gate_pass':all(gates.values())}
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print({k:metrics[k] for k in ('fixed/6/ranked/False','fixed/6/marginal/False','fixed/6/balanced/False')},gates)
if __name__=='__main__':main()
