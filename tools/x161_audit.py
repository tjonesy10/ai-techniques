"""Independent brute-force snapshot and receipt verifier for research comparisons."""
import collections,copy,gzip,hashlib,json,pathlib,sys
DIMS=['family','quality_metric','quality_direction','cost_metric','cost_unit','cost_kind','boundary']
def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def h(x):return hashlib.sha256(canon(x).encode()).hexdigest()
def rank(tag,x):return hashlib.sha256(f'{tag}:{x}'.encode()).hexdigest()
def sig(x):return [x[k] for k in DIMS]
def snapshots(source,plan):
    originals={x['id']:x for x in source};current={};pv=collections.Counter();fv=collections.Counter();result=[]
    # Validate exact initial/wave assignment independent of runner.
    byfamily=collections.defaultdict(list)
    for i,x in originals.items():byfamily[x['family']].append(i)
    expected=[set(),set(),set()]
    for ids in byfamily.values():
        ids=sorted(ids,key=lambda i:rank('arrive',i));half=(len(ids)+1)//2
        expected[0].update(ids[:half]);expected[1].update(ids[half::2]);expected[2].update(ids[half+1::2])
    for n in range(3):
        rows=plan['waves'][n];assert len(rows)==len(expected[n]) and {i for i,a in rows}==expected[n] and all(a=='original' for i,a in rows)
    changed=sorted(originals,key=lambda i:rank('revise',i))[:25]
    assert plan['waves'][3]==[[i,'cost' if j<12 else 'withdraw' if j<20 else 'boundary'] for j,i in enumerate(changed)]
    assert plan['waves'][4]==[[i,'original'] for i in changed]
    # Task census: all point summaries and frontier, independently sorted pair records.
    expected_tasks={f'{kind}:{i}' for kind in ('summary','frontier') for i in originals}
    pairgroups=[[],[]]
    for x in source:
        for y in source:
            if x['id']!=y['id']:
                a,b=x['id'],y['id'];pairgroups[int(sig(x)!=sig(y))].append((rank('pair',a+'|'+b),'pair:'+a+'|'+b))
    for rows in pairgroups:expected_tasks.update(x[1] for x in sorted(rows)[:128])
    assert len(plan['tasks'])==len(expected_tasks) and {t['id'] for t in plan['tasks']}==expected_tasks
    for t in plan['tasks']:
        assert t['a'] in originals
        if t['kind']=='pair':assert t['id']==f"pair:{t['a']}|{t['b']}" and t['b'] in originals
        else:assert t['id']==t['kind']+':'+t['a'] and t['family']==originals[t['a']]['family']
    for events in plan['waves']:
        for i,act in events:
            x=copy.deepcopy(originals[i]);pv[i]+=1;fv[x['family']]+=1
            if act=='withdraw':del current[i];continue
            if act=='cost':x['cost_value']=1.25*x['cost_value']+.001
            if act=='boundary':x['boundary']+=' | simulated conflicting measurement scope'
            current[i]=x
        result.append((copy.deepcopy(current),dict(pv),dict(fv)))
    assert result[-1][0]==originals
    return result
def dependency(snapshot,t):
    rows,p,f=snapshot;keys=[('P',t['a'])]
    if t['kind']=='pair':keys.append(('P',t['b']))
    if t['kind']=='frontier':keys.append(('F',t['family']))
    return [[kind,i,(p if kind=='P' else f).get(i,0)] for kind,i in keys]
def evidence(snapshot,t):
    rows=snapshot[0];ids=[t['a']]
    if t['kind']=='pair':ids.append(t['b'])
    if t['kind']=='frontier':ids=sorted(set(ids+[i for i,v in rows.items() if v['family']==t['family']]))
    return h([(i,h(rows[i]) if i in rows else None) for i in ids])
def better(a,b):
    cost=a['cost_value']-b['cost_value']
    quality=(a['quality_value']-b['quality_value'])*(1 if a['quality_direction']=='higher' else -1)
    return cost<=0 and quality>=0 and (cost<0 or quality>0)
def oracle(snapshot,t,numeric=False):
    rows=snapshot[0]
    if t['a'] not in rows:return {'status':'MISSING'},0
    a=rows[t['a']]
    if t['kind']=='summary':return dict(status='OK',quality=a['quality_value'],cost=a['cost_value'],signature=sig(a),run_id=a['run_id']),0
    if t['kind']=='pair':
        if t['b'] not in rows:return {'status':'MISSING'},0
        b=rows[t['b']]
        if not numeric and sig(a)!=sig(b):return {'status':'INCOMPARABLE'},1
        return dict(status='OK',quality_delta=a['quality_value']-b['quality_value'],cost_delta=a['cost_value']-b['cost_value'],dominates=better(a,b)),1
    peers=[x for x in rows.values() if x['family']==a['family']]
    if not numeric and any(sig(x)!=sig(a) for x in peers):return {'status':'INCONSISTENT'},len(peers)
    witnesses=sorted(x['id'] for x in peers if x['id']!=a['id'] and better(x,a))
    return dict(status='OK',on_frontier=len(witnesses)==0,witnesses=witnesses),len(peers)
def verify_row(r,t,policy,wave,worlds,previous):
    assert r['task']==t['id'] and 0<=r['created_wave']<=wave
    latest=dependency(worlds[wave],t);creation=r['created_wave'];deps=dependency(worlds[creation],t)
    assert r['source_deps']==deps and evidence(worlds[creation],t)==r['evidence']
    hit=False
    if policy.endswith('cache') and previous:
        old=previous['source_deps']
        hit=([x for x in old if x[0]=='P']==[x for x in latest if x[0]=='P']) if policy=='point_cache' else old==latest
    assert r['hit']==hit and (creation==previous['created_wave'] if hit else creation==wave)
    expected,work=oracle(worlds[creation],t,policy=='numeric')
    guard=deps==latest;assert r['release_guard']==guard
    assert r['work']==(0 if hit else work)
    assert r['answer']==(expected if guard or policy in ('numeric','point_cache') else {'status':'HOLD'})
    current,_=oracle(worlds[wave],t);return r['answer']==current,not guard and r['answer']['status']!='HOLD'
def late_check(r,t,wave,worlds,previous):
    assert r['task']==t['id'] and r['from_wave']==wave-1
    assert r['source_deps']==previous['source_deps'] and r['evidence']==previous['evidence']
    current=dependency(worlds[wave],t);assert r['current_deps']==current
    release=previous['source_deps']==current
    assert r['release']==release
    if release:assert r['answer']==previous['answer']==oracle(worlds[wave],t)[0]
    else:assert r['answer']=={'status':'HOLD'}
    return release
def main():
    d=pathlib.Path(sys.argv[1]);a=pathlib.Path(sys.argv[2]);b=pathlib.Path(sys.argv[3]);out=pathlib.Path(sys.argv[4])
    raw=(d/'source.jsonl').read_bytes();pin=json.loads((d/'source-manifest.json').read_text());assert hashlib.sha256(raw).hexdigest()==pin['sha256']
    source=[json.loads(l) for l in raw.splitlines()];assert len(source)==pin['rows']==277
    p=json.loads((d/'plan.json').read_text());worlds=snapshots(source,p);tasks=p['tasks']
    assert a.read_bytes()==b.read_bytes()
    rows=json.loads(gzip.decompress(a.read_bytes()));assert len(rows)==5
    totals=collections.defaultdict(collections.Counter);waves=[];late_stats=collections.Counter();prev={}
    for wave,rec in enumerate(rows):
        assert rec['wave']==wave
        roundstats=collections.defaultdict(collections.Counter)
        for pol in ('numeric','exact','point_cache','dependency_cache'):
            answers=rec['rounds'][pol];assert len(answers)==len(tasks)
            old=prev.get(pol,{})
            for t,r in zip(tasks,answers):
                correct,stale=verify_row(r,t,pol,wave,worlds,old.get(t['id']))
                for st in (totals[pol],roundstats[pol]):
                    st.update(n=1,correct=int(correct),stale_release=int(stale),evaluations=int(not r['hit']),hits=int(r['hit']),work=r['work'])
            prev[pol]={r['task']:r for r in answers}
        if wave:
            assert len(rec['late'])==len(tasks)
            old=rows[wave-1]['rounds']['dependency_cache']
            for task,late,prior in zip(tasks,rec['late'],old):
                release=late_check(late,task,wave,worlds,prior);late_stats.update(total=1,unaffected_released=int(release),stale_held=int(not release))
        else:assert not rec['late']
        waves.append(roundstats)
    controls=0
    # Select known comparable pair with real result and missing query in first snapshot.
    taski=next(i for i,t in enumerate(tasks) if t['kind']=='pair' and rows[4]['rounds']['dependency_cache'][i]['answer']['status']=='OK')
    missi=next(i for i,t in enumerate(tasks) if rows[0]['rounds']['dependency_cache'][i]['answer']['status']=='MISSING')
    froni=next(i for i,t in enumerate(tasks) if t['kind']=='frontier')
    for kind,i,wave in [('delta',taski,4),('pair_context',taski,4),('family_revision',froni,4),('missing',missi,0),('scope_digest',froni,4)]:
        r=copy.deepcopy(rows[wave]['rounds']['dependency_cache'][i]);t=tasks[i]
        if kind=='delta':r['answer']['cost_delta']+=1
        elif kind=='pair_context':r['task']='pair:unrelated'
        elif kind=='family_revision':r['source_deps'][-1][2]+=1
        elif kind=='missing':r['answer']={'status':'OK'}
        elif kind=='scope_digest':r['evidence']='0'*64
        try:verify_row(r,t,'dependency_cache',wave,worlds,rows[wave-1]['rounds']['dependency_cache'][i] if wave else None)
        except AssertionError:controls+=1
    wave=1;i=next(i for i,x in enumerate(rows[wave]['late']) if not x['release'])
    r=copy.deepcopy(rows[wave]['late'][i]);r['release']=True
    try:late_check(r,tasks[i],wave,worlds,rows[wave-1]['rounds']['dependency_cache'][i])
    except AssertionError:controls+=1
    assert controls==6
    dcache=totals['dependency_cache'];exact=totals['exact'];naive=totals['point_cache']
    gates=dict(correct=dcache['correct']==dcache['n'],zero_stale=dcache['stale_release']==0,eval_reduction=dcache['evaluations']<=.8*exact['evaluations'],naive_failure=naive['stale_release']>0 and naive['correct']<naive['n'],unaffected_preserved=late_stats['unaffected_released']>0,repeat=True)
    summary=dict(total_tasks=len(tasks),waves=waves,totals=totals,late=late_stats,gates=gates,passed=all(gates.values()),corruptions_rejected=controls,eval_reduction=1-dcache['evaluations']/exact['evaluations'])
    out.write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
