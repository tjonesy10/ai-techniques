"""Independent Decimal and exact scope/source verifier; no compiler import."""
import collections,copy,gzip,hashlib,json,math,pathlib,sys
from decimal import Decimal
SIG=('family','quality_metric','quality_direction','cost_metric','cost_unit','cost_kind','boundary')
def canon(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def h(v):return hashlib.sha256(canon(v).encode()).hexdigest()
def sig(p):return [p[k] for k in SIG]
def d(v):return Decimal(str(v))
def expected(c,points,typed=True):
    a=points.get(c['a']);b=points.get(c['b']) if c['b'] is not None else None
    if a is None or (c['b'] is not None and b is None):return 'MISSING',None,None
    if typed:
        if c['a_digest']!=h(a) or c['b_digest']!=(h(b) if b else None):return 'STALE',None,None
        if c['scope_digest']!=h(sig(a)):return 'SCOPE_MISMATCH',None,None
        if b and sig(a)!=sig(b):return 'INCOMPARABLE',None,None
    axis=c['axis'];op=c['op']
    if op=='dominates' and axis=='both' and b:
        quality=(d(a['quality_value'])-d(b['quality_value']))*(1 if a['quality_direction']=='higher' else -1);cost=d(a['cost_value'])-d(b['cost_value'])
        v=quality>=0 and cost<=0 and (quality>0 or cost<0);u='boolean'
    elif axis in ('quality','cost'):
        k=axis+'_value';v=d(a[k]);u=a['quality_metric'] if axis=='quality' else a['cost_unit']
        if op=='value' and b is None:pass
        elif op=='delta' and b:v-=d(b[k])
        elif op=='percent_cost_change' and axis=='cost' and b and d(b[k])>0:v=(v-d(b[k]))/d(b[k])*100;u='percent'
        else:return 'UNSUPPORTED',None,None
    else:return 'UNSUPPORTED',None,None
    if typed and c['unit']!=u:return 'UNIT_MISMATCH',None,None
    if not same(v,c['expected']):return 'VALUE_MISMATCH',None,None
    return 'VALID',v,u
def same(a,b):
    if type(a)==bool or type(b)==bool:return type(a)==type(b)==bool and a==b
    return abs(d(a)-d(b))<=max(Decimal('1e-10'),Decimal('1e-9')*max(abs(d(a)),abs(d(b))))
def verify(case,row,points):
    c=case['claim'];assert row['id']==case['id'];status,v,u=expected(c,points);compiled=row['compiled']
    assert compiled['status']==status and row['numeric']==(expected(c,points,False)[0]=='VALID')
    assert case['expected_valid']==(status=='VALID')
    if status!='VALID':assert compiled['rendered'] is None and compiled['source_refs']==[] and compiled['computed'] is None;return
    assert same(v,compiled['computed']) and compiled['unit']==u and compiled['scope_digest']==c['scope_digest']
    a=points[c['a']];b=points[c['b']] if c['b'] else None;refs=[dict(id=x['id'],run_id=x['run_id'],label=x['label'],digest=h(x)) for x in [a]+([b] if b else [])]
    assert refs==compiled['source_refs']
    who='; '.join(side+': '+json.dumps(x['label'],ensure_ascii=False)+' ['+x['id']+'; '+x['run_id']+']' for side,x in zip(('A','B'),refs))
    phrase={'value':'value','delta':'signed difference A minus B','percent_cost_change':'percent cost change (A relative to B)','dominates':'A dominates B'}[c['op']]
    metric=a['quality_metric']+' and '+a['cost_metric'] if c['op']=='dominates' else a[c['axis']+'_metric']
    statement=f'Within {a["family"]}, {who}. {phrase} ({metric}) = {json.dumps(compiled["computed"])} {u}. Scope: {a["boundary"]}'
    assert compiled['rendered']==statement
def main():
    b=pathlib.Path(sys.argv[1]);a=pathlib.Path(sys.argv[2]);r=pathlib.Path(sys.argv[3]);out=pathlib.Path(sys.argv[4])
    raw=(b/'source.jsonl').read_bytes();pin=json.loads((b/'source-manifest.json').read_text());assert hashlib.sha256(raw).hexdigest()==pin['sha256']
    points={p['id']:p for p in map(json.loads,raw.splitlines())};assert len(points)==pin['rows']
    cases=json.loads((b/'plan.json').read_text());assert a.read_bytes()==r.read_bytes()
    receipts=json.loads(gzip.decompress(a.read_bytes()));assert len(receipts)==len(cases) and len({c['id'] for c in cases})==len(cases)
    census=collections.Counter(c['kind'] for c in cases)
    assert census['valid']==64 and census['cross']==48 and all(census[k]==64 for k in ('value','unit','source','scope','missing'))
    assert census['zero_denominator']>0
    ops=collections.Counter(c['claim']['op'] for c in cases if c['expected_valid']);assert all(ops[k]==16 for k in ('value','delta','percent_cost_change','dominates'))
    metrics=collections.defaultdict(collections.Counter)
    for c,row in zip(cases,receipts):
        verify(c,row,points);s=row['compiled'];metrics[c['kind']].update(n=1,compiler_accept=int(s['status']=='VALID'),numeric_accept=int(row['numeric']),rendered=int(s['rendered'] is not None))
    controls=0;i=next(i for i,x in enumerate(cases) if x['expected_valid'] and x['claim']['op']=='delta')
    for k in ('status','rendered','run','computed','scope','case'):
        row=copy.deepcopy(receipts[i]);cc=row['compiled']
        if k=='status':cc['status']='WRONG'
        elif k=='rendered':cc['rendered']+=' unsupported claim'
        elif k=='run':cc['source_refs'][0]['run_id']='wrong-run'
        elif k=='computed':cc['computed']+=1
        elif k=='scope':cc['scope_digest']='bad-scope'
        else:row['id']='wrong'
        try:verify(cases[i],row,points)
        except AssertionError:controls+=1
    assert controls==6
    bad=sum(v['compiler_accept'] for k,v in metrics.items() if k!='valid')
    naive_bad=sum(v['numeric_accept'] for k,v in metrics.items() if k!='valid')
    gates=dict(valid_all=metrics['valid']['compiler_accept']==64,invalid_zero=bad==0,render_zero=sum(v['rendered'] for k,v in metrics.items() if k!='valid')==0,naive_bad=naive_bad>=48,repeat=True)
    report=dict(cases=len(cases),census=census,metrics=metrics,invalid_compiler=bad,invalid_numeric=naive_bad,gates=gates,passed=all(gates.values()),corruptions_rejected=controls)
    out.write_text(json.dumps(report,indent=2)+'\n')
    (b/'verified-claim-book.md').write_text('# Verified claims from the frozen comparison ledger\n\nThese structured claims were compiled against the pinned snapshot; they do not validate original papers or current mutable source state.\n\n'+''.join('- '+r['compiled']['rendered']+'\n' for r in receipts if r['compiled']['status']=='VALID'))
    print(json.dumps(report,indent=2))
if __name__=='__main__':main()
