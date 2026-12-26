"""Independent source/goal replay and publication identity check."""
import collections,copy,gzip,hashlib,json,pathlib
from x164_audit import resolve,agrees
from x163_audit import hashobj
RUN=pathlib.Path(__file__).resolve().parents[1]/'runs/X167-dev-001'
SOURCE=RUN.parent/'X163-dev-001'
def load(p):return json.loads(p.read_text())
def validate_prepared(p,goal,version,dep,expect,points):
    assert p['goal']==goal and p['version']==version and p['dependency']==dep
    assert agrees({'output':p['output']},points,expect)
    assert p['id']==hashobj(['prepared-v1',goal,version,dep,p['output']])
def validate_publication(result,status,prepared,world,expect):
    assert result['status']==status
    if status in ('PUBLISHED','ALREADY_PUBLISHED'):
        assert result['publication']==hashobj(['publication-v1',prepared['goal'],prepared['version'],prepared['dependency']])
        assert result['output']==prepared['output'] and agrees(result,world,expect)
    else:assert result['publication'] is None and result['output'] is None
def validate(scenario,original,qs,r):
    world=copy.deepcopy(original);q=qs[scenario['query_id']]
    old,old_dep=resolve(q,original,original)
    for p in scenario['upserts']:world[p['id']]=p
    for i in scenario['withdrawals']:del world[i]
    changed=bool(scenario['new_query_id']);current_q=qs[scenario['new_query_id']] if changed else q
    expected,dep=resolve(current_q,original,world)
    version=2 if changed else 1
    validate_prepared(r['initial'],scenario['id'],1,old_dep,old,original)
    validate_prepared(r['current'],scenario['id'],version,dep,expected,world)
    status='STALE_GOAL' if changed else 'STALE_SOURCE' if old_dep!=dep else ('PUBLISHED' if old['status']=='READY' else 'HOLD_'+old['status'])
    validate_publication(r['first'],status,r['initial'],original,old)
    second='ALREADY_PUBLISHED' if status=='PUBLISHED' else 'PUBLISHED' if expected['status']=='READY' else 'HOLD_'+expected['status']
    validate_publication(r['second'],second,r['current'],world,expected)
    retry='ALREADY_PUBLISHED' if expected['status']=='READY' else second
    validate_publication(r['retry'],retry,r['current'],world,expected)
    assert r['baseline_release']==(old['status']=='READY')
    want=[] if expected['status']!='READY' else [dict(id=r['second']['publication'],output=r['second']['output'])]
    assert r['view']==want
    return dict(first=status,second=second,baseline_stale=int(r['baseline_release'] and status in ('STALE_SOURCE','STALE_GOAL')),ready_current=int(expected['status']=='READY'))
def validate_crash(scenario,original,qs,r):
    world=copy.deepcopy(original)
    for p in scenario['upserts']:world[p['id']]=p
    for i in scenario['withdrawals']:del world[i]
    q=qs[scenario['new_query_id'] or scenario['query_id']]
    expected,dep=resolve(q,original,world);version=2 if scenario['new_query_id'] else 1
    prepared=r['prepared'];validate_prepared(prepared,scenario['id'],version,dep,expected,world)
    before=r['crash']=='before_commit'
    assert r['exitcode']==(71 if before else 72) and r['before']==(0 if before else 1) and r['after']==1
    validate_publication(r['retry'],'PUBLISHED' if before else 'ALREADY_PUBLISHED',prepared,world,expected)
    validate_publication(r['again'],'ALREADY_PUBLISHED',prepared,world,expected)
    assert r['view']==[dict(id=r['retry']['publication'],output=r['retry']['output'])]
def main():
    base={p['id']:p for p in map(json.loads,(SOURCE/'source.jsonl').read_text().splitlines())}
    qs={q['id']:q for q in load(SOURCE/'plan.json')};plan=load(RUN/'plan.json')
    scenarios={r['id']:r for r in plan['scenarios']};data=json.loads(gzip.decompress((RUN/'receipts.json.gz').read_bytes()))
    assert len(scenarios)==len(data['scenarios'])==96 and {r['scenario'] for r in data['scenarios']}==set(scenarios)
    first=collections.Counter();second=collections.Counter();wrong=0;current=0
    for r in data['scenarios']:
        stats=validate(scenarios[r['scenario']],base,qs,r);first[stats['first']]+=1;second[stats['second']]+=1;wrong+=stats['baseline_stale'];current+=stats['ready_current']
    assert len(data['crashes'])==24 and [(r['scenario'],r['crash']) for r in data['crashes']]==[(r['scenario'],r['crash']) for r in plan['crashes']]
    for r in data['crashes']:validate_crash(scenarios[r['scenario']],base,qs,r)
    sample=next(r for r in data['scenarios'] if r['second']['status']=='PUBLISHED')
    bad=[]
    for field in ('version','dependency','id'):
        r=copy.deepcopy(sample);r['current'][field]='tampered';bad.append(r)
    r=copy.deepcopy(sample);r['second']['output']['receipt']['computed']=99999;bad.append(r)
    r=copy.deepcopy(sample);r['retry']['status']='PUBLISHED';bad.append(r)
    r=copy.deepcopy(sample);r['view']=[];bad.append(r)
    rejected=0
    for r in bad:
        try:validate(scenarios[r['scenario']],base,qs,r)
        except (AssertionError,KeyError,TypeError,ValueError):rejected+=1
    result=dict(scenarios=96,phase_decisions=192,first_status=first,second_status=second,unsafe_baseline_stale_releases=wrong,current_ready=current,crashes_checked=24,corruptions_rejected=rejected,gates=dict(all_phase_decisions=True,zero_stale=True,all_retries=True,crashes_exact=True,baseline_failure=wrong>0,repeat=(RUN/'receipts.json.gz').read_bytes()==(RUN/'repeat.json.gz').read_bytes(),corruptions=rejected==6))
    result['passed']=all(result['gates'].values());(RUN/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2));assert result['passed']
if __name__=='__main__':main()
