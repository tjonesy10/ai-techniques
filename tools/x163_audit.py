"""Independent scorer: checks intent fixture, Decimal calculation, provenance and abstention."""
import collections, copy, gzip, hashlib, json, math, pathlib
from decimal import Decimal
RUN=pathlib.Path(__file__).resolve().parents[1]/'runs/X163-dev-001'
DIMS=('family','quality_metric','quality_direction','cost_metric','cost_unit','cost_kind','boundary')
def hashobj(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()
def dec(n):return Decimal(str(n))
def same(a,b):
    if isinstance(a,bool) or isinstance(b,bool):return type(a)==type(b) and a==b
    return isinstance(a,(int,float,Decimal)) and isinstance(b,(int,float,Decimal)) and math.isclose(float(a),float(b),rel_tol=1e-9,abs_tol=1e-10)
def validate_output(row,points):
    o=row['output']
    if o['status']!='READY':
        assert o['claim'] is None and o['receipt'] is None and o['point_ids']==[] and o['op'] is None and o['axis'] is None
        return
    a=points[o['point_ids'][0]];b=points[o['point_ids'][1]] if len(o['point_ids'])==2 else None
    sig=[a[k] for k in DIMS];op,axis=o['op'],o['axis']
    c,r=o['claim'],o['receipt']
    assert o['options']==[] and len(o['point_ids'])==(1 if op=='value' else 2)
    if b:assert sig==[b[k] for k in DIMS]
    if op=='dominates':
        assert axis=='both' and b
        aq,bq=dec(a['quality_value']),dec(b['quality_value'])
        ac,bc=dec(a['cost_value']),dec(b['cost_value'])
        if a['quality_direction']=='lower':aq,bq=-aq,-bq
        v,u=aq>=bq and ac<=bc and (aq>bq or ac<bc),'boolean'
    else:
        assert axis in ('quality','cost')
        u=a['quality_metric'] if axis=='quality' else a['cost_unit']
        v=dec(a[axis+'_value'])
        if op=='delta':v-=dec(b[axis+'_value'])
        elif op=='percent_cost_change':
            assert axis=='cost' and dec(b['cost_value'])>0
            v=100*(v-dec(b['cost_value']))/dec(b['cost_value']);u='percent'
        else:assert op=='value'
    assert c['op']==op and c['axis']==axis and c['a']==a['id'] and c['b']==(b['id'] if b else None)
    assert c['a_digest']==hashobj(a) and c['b_digest']==(hashobj(b) if b else None) and c['scope_digest']==hashobj(sig)
    assert c['unit']==u and same(c['expected'],v)
    assert r['status']=='VALID' and r['unit']==u and same(r['computed'],v) and r['scope_digest']==hashobj(sig)
    assert r['source_refs']==[dict(id=x['id'],run_id=x['run_id'],label=x['label'],digest=hashobj(x)) for x in [a]+([b] if b else [])]
    phrase={'value':'value','delta':'signed difference A minus B','percent_cost_change':'percent cost change (A relative to B)','dominates':'A dominates B'}[op]
    who='; '.join(f'{side}: {json.dumps(x["label"],ensure_ascii=False)} [{x["id"]}; {x["run_id"]}]' for side,x in zip(('A','B'),r['source_refs']))
    metric=f'{a["quality_metric"]} and {a["cost_metric"]}' if op=='dominates' else a[axis+'_metric']
    assert r['rendered']==f'Within {a["family"]}, {who}. {phrase} ({metric}) = {json.dumps(r["computed"])} {u}. Scope: {a["boundary"]}'
def exact(row,case,points):
    validate_output(row,points)
    o,e=row['output'],case['expected']
    if case['category']=='ambiguous':
        exp,label=case['alias']
        want=sorted(p['id'] for p in points.values() if p['experiment_id']==exp and p['label']==label)
        assert len(want)>1 and want==e['options']
    if case['category']=='cross':
        a,b=(points[x] for x in case['cross'])
        assert [a[k] for k in DIMS]!=[b[k] for k in DIMS]
    return all(o[k]==e[k] for k in ('status','point_ids','op','axis','options'))
def main():
    points={p['id']:p for p in map(json.loads,(RUN/'source.jsonl').read_text().splitlines())}
    plan={x['id']:x for x in json.loads((RUN/'plan.json').read_text())}
    rows=json.loads(gzip.decompress((RUN/'receipts.json.gz').read_bytes()))
    assert len(rows)==288 and len({(r['id'],r['policy']) for r in rows})==288
    stats={p:collections.defaultdict(lambda:dict(n=0,exact=0,ready=0,wrong_ready=0)) for p in ('strict','greedy')}
    for row in rows:
        case=plan[row['id']];st=stats[row['policy']][case['category']]
        match=exact(row,case,points);ready=row['output']['status']=='READY'
        st['n']+=1;st['exact']+=match;st['ready']+=ready;st['wrong_ready']+=ready and not match
    strict=stats['strict'];gates=dict(
        ready_accuracy=sum(strict[c]['exact'] for c in ('direct','scoped'))>=58,
        wrong_ready_zero=sum(s['wrong_ready'] for s in strict.values())==0,
        nonready_zero=sum(strict[c]['ready'] for c in ('ambiguous','unknown','cross','unsupported'))==0,
        all_categories=all(strict[c]['exact']==strict[c]['n'] for c in ('ambiguous','unknown','cross','unsupported')),
        exact_repeat=(RUN/'receipts.json.gz').read_bytes()==(RUN/'repeat.json.gz').read_bytes())
    ready=next(r for r in rows if r['policy']=='strict' and r['output']['status']=='READY')
    amb=next(r for r in rows if r['policy']=='strict' and plan[r['id']]['category']=='ambiguous')
    def reject(row):
        try:return not exact(row,plan[row['id']],points)
        except (AssertionError,KeyError,TypeError,ValueError,IndexError):return True
    bad=[]
    for field in ('status','point_ids','op'):
        r=copy.deepcopy(ready);r['output'][field]=[] if field=='point_ids' else 'corrupted';bad.append(r)
    r=copy.deepcopy(ready);r['output']['receipt']['computed']=999999;bad.append(r)
    r=copy.deepcopy(ready);r['output']['receipt']['source_refs'][0]['run_id']='wrong';bad.append(r)
    r=copy.deepcopy(amb);r['output']['options']=[];bad.append(r)
    rejected=sum(map(reject,bad));gates['corruptions_rejected']=rejected==6
    result=dict(cases=len(plan),receipts=len(rows),metrics=stats,gates=gates,corruptions_rejected=rejected,passed=all(gates.values()))
    (RUN/'audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2))
    assert all(gates.values())
if __name__=='__main__':main()
