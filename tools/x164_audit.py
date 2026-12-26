"""Independent replay of simulated observations and expected controlled text outcomes."""
import collections,copy,hashlib,json,lzma,pathlib,re
from x163_audit import validate_output
RUN=pathlib.Path(__file__).resolve().parents[1]/'runs/X164-dev-001'
DIMS=('family','quality_metric','quality_direction','cost_metric','cost_unit','cost_kind','boundary')
def hashobj(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def read(path):return json.loads(path.read_text())
def snapshots(original,mutations):
    p=copy.deepcopy(original);out=[]
    for wave in mutations:
        for e in wave:
            kind=e['action']
            if kind=='restore':p=copy.deepcopy(original)
            elif kind=='add':p[e['row']['id']]=copy.deepcopy(e['row'])
            elif kind=='withdraw':
                if e['id'] in p:del p[e['id']]
            elif e['id'] in p:
                r=p[e['id']]
                if kind=='cost':r['cost_value']=0.001+r['cost_value']*1.25
                elif kind=='boundary':r['boundary']=r['boundary']+' | simulated revised scope'
        out.append(copy.deepcopy(p))
    return out
def references(case,original):
    e=case['expected'];category=case['category'];question=case['question']
    if category=='scoped':
        return [('alias',original[i]['experiment_id'].casefold(),original[i]['label'].casefold(),original[i]['family']) for i in e['point_ids']]
    if category=='ambiguous':return [('alias',case['alias'][0].casefold(),case['alias'][1].casefold(),None)]
    if category=='direct':return [('id',i.casefold()) for i in e['point_ids']]
    if category=='cross':return [('id',i.casefold()) for i in case['cross']]
    if category=='unknown' and 'X999/' in question:
        label=question.split('"')[1];return [('alias','x999',label.casefold(),None)]
    token=next(t for t in re.split(r'[ ?.]',question) if t.startswith('FP-'))
    return [('id',token.casefold())]
def resolve(case,original,world):
    deps=[];sets=[]
    for ref in references(case,original):
        if ref[0]=='id':
            candidates=sorted(i for i in world if i.casefold()==ref[1])
            deps.append(['id',ref[1],[candidates[0],hashobj(world[candidates[0]])] if candidates else None])
        else:
            _,exp,label,family=ref
            candidates=sorted(i for i,p in world.items() if p['experiment_id'].casefold()==exp and p['label'].casefold()==label and (family is None or p['family']==family))
            deps.append(['alias',[exp,label,family],[[i,hashobj(world[i])] for i in candidates]])
        sets.append(candidates)
    dep=hashobj(['controlled-query-v1',case['question'],deps])
    def hold(status,options=()):return dict(status=status,options=list(options),point_ids=[],op=None,axis=None),dep
    for candidates in sets:
        if not candidates:return hold('UNKNOWN_REFERENCE')
        if len(candidates)>1:return hold('CLARIFY_REFERENCE',candidates)
    ids=[s[0] for s in sets]
    cat=case['category']
    if cat=='unsupported':return hold('CLARIFY_OPERATION')
    if len(ids)==2 and any(world[ids[0]][k]!=world[ids[1]][k] for k in DIMS):return hold('INCOMPARABLE')
    if cat=='unknown':op,axis='value','quality'
    elif cat=='ambiguous':op,axis='value','cost'
    elif cat=='cross':op,axis='dominates','both'
    else:op,axis=case['expected']['op'],case['expected']['axis']
    if op=='percent_cost_change' and world[ids[1]]['cost_value']<=0:return hold('CLARIFY_OPERATION')
    return dict(status='READY',options=[],point_ids=ids,op=op,axis=axis),dep
def agrees(row,world,expected):
    try:
        validate_output(row,world)
        return all(row['output'][k]==v for k,v in expected.items())
    except (AssertionError,KeyError,TypeError,ValueError,IndexError):return False
def main():
    original={r['id']:r for r in map(json.loads,(RUN/'source.jsonl').read_text().splitlines())}
    questions={q['id']:q for q in read(RUN/'questions.json')}
    worlds=snapshots(original,read(RUN/'mutations.json'))
    oracle={(w,i):resolve(q,original,p) for w,p in enumerate(worlds) for i,q in questions.items()}
    rows=json.loads(lzma.decompress((RUN/'receipts.json.xz').read_bytes()))
    by={(r['wave'],r['id'],r['policy']):r for r in rows}
    assert len(rows)==len(by)==len(questions)*(6*3+5)
    stats={k:collections.Counter() for k in ('exact','point','dependency','late')}
    def audit(row):
        w,i,policy=row['wave'],row['id'],row['policy']
        expect,dep=oracle[w,i]
        assert row['current']==dep
        if policy=='late':
            prev=by[w-1,i,'dependency'];old=oracle[prev['created'],i][1]
            assert row['created']==prev['created'] and row['dependency']==old==prev['dependency']
            release=old==dep
            assert row['release']==release
            if release:
                assert row['output']==prev['output'] and agrees(row,worlds[w],expect)
            else:assert row['output'] is None
            return dict(n=1,release=int(release),held=int(not release))
        created=row['created'];old_expect,old_dep=oracle[created,i]
        assert 0<=created<=w and row['dependency']==old_dep
        assert agrees(row,worlds[created],old_expect), (w,i,policy,row['output'])
        if row['hit']:
            assert created<w and row['output']==by[created,i,policy]['output']
        else:assert created==w
        ok=agrees(row,worlds[w],expect)
        stale=old_dep!=dep
        if policy!='point':assert ok and not stale
        return dict(n=1,correct=int(ok),stale=int(stale),wrong_ready=int(not ok and row['output']['status']=='READY'),evaluations=int(not row['hit']),hits=int(row['hit']))
    for r in rows:stats[r['policy']].update(audit(r))
    samples=[r for r in rows if r['policy']=='dependency' and r['output']['status']=='READY']
    late=next(r for r in rows if r['policy']=='late' and not r['release'])
    bad=[]
    for field,value in [('current','bad'),('dependency','bad'),('created',99),('hit',True)]:
        r=copy.deepcopy(samples[0]);r[field]=value;bad.append(r)
    r=copy.deepcopy(samples[0]);r['output']['receipt']['computed']=99999;bad.append(r)
    r=copy.deepcopy(late);r['release']=True;bad.append(r)
    rejected=0
    for r in bad:
        try:audit(r)
        except (AssertionError,KeyError,IndexError,ValueError,TypeError):rejected+=1
    gates=dict(exact=stats['dependency']['correct']==864,zero_stale=stats['dependency']['stale']==0,late=stats['late']['n']==720,less_work=stats['dependency']['evaluations']<=.8*stats['exact']['evaluations'],baseline_failure=stats['point']['wrong_ready']>0,repeat=(RUN/'receipts.json.xz').read_bytes()==(RUN/'repeat.json.xz').read_bytes(),corruptions=rejected==6)
    result=dict(metrics=stats,gates=gates,corruptions_rejected=rejected,receipts=len(rows),passed=all(gates.values()))
    (RUN/'audit.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print(json.dumps(result,indent=2));assert all(gates.values())
if __name__=='__main__':main()
