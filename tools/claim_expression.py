"""Compile structured research claims from typed frontier records; no freeform prose accepted."""
from __future__ import annotations
import argparse,hashlib,json,math,pathlib
DIMS=('family','quality_metric','quality_direction','cost_metric','cost_unit','cost_kind','boundary')
FIELDS={'op','axis','a','b','a_digest','b_digest','scope_digest','unit','expected'}
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def scope(p):return [p[k] for k in DIMS]
def load_points(path):
    rows=[json.loads(l) for l in pathlib.Path(path).read_text().splitlines() if l.strip()]
    result={p['id']:p for p in rows}
    if len(result)!=len(rows):raise ValueError('duplicate point ID')
    return result
def calculate(op,axis,a,b):
    if op=='dominates' and axis=='both' and b is not None:
        av,bv=a['quality_value'],b['quality_value']
        if a['quality_direction']=='lower':av,bv=-av,-bv
        c,d=a['cost_value'],b['cost_value']
        return bool(av>=bv and c<=d and (av>bv or c<d)),'boolean'
    if axis not in ('quality','cost'):raise ValueError('unsupported axis')
    key=axis+'_value';v=a[key];unit=a['quality_metric'] if axis=='quality' else a['cost_unit']
    if type(v) not in (int,float) or not math.isfinite(v):raise ValueError('invalid number')
    if op=='value' and b is None:return v,unit
    if b is None:raise ValueError('comparison missing B')
    w=b[key]
    if type(w) not in (int,float) or not math.isfinite(w):raise ValueError('invalid number')
    if op=='delta':return v-w,unit
    if op=='percent_cost_change' and axis=='cost' and w>0:return 100*(v-w)/w,'percent'
    raise ValueError('unsupported operation or denominator')
def equal(a,b):
    if type(a)==bool or type(b)==bool:return type(a)==type(b)==bool and a==b
    return type(a) in (int,float) and type(b) in (int,float) and math.isfinite(a) and math.isfinite(b) and math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-10)
def compile_claim(c,points):
    # All metadata is verified from observed source records, not accepted caller labels.
    def fail(status):return dict(status=status,rendered=None,source_refs=[],computed=None)
    if not isinstance(c,dict) or set(c)!=FIELDS:return fail('UNSUPPORTED')
    if not all(isinstance(c[k],str) for k in ('op','axis','a','a_digest','scope_digest','unit')) or (c['b'] is not None and not isinstance(c['b'],str)) or (c['b_digest'] is not None and not isinstance(c['b_digest'],str)):return fail('UNSUPPORTED')
    a=points.get(c['a']);b=points.get(c['b']) if c['b'] is not None else None
    if a is None or (c['b'] is not None and b is None):return fail('MISSING')
    if c['a_digest']!=digest(a) or c['b_digest']!=(digest(b) if b is not None else None):return fail('STALE')
    if c['scope_digest']!=digest(scope(a)):return fail('SCOPE_MISMATCH')
    if b is not None and scope(a)!=scope(b):return fail('INCOMPARABLE')
    try:v,unit=calculate(c['op'],c['axis'],a,b)
    except (ValueError,TypeError,KeyError,OverflowError):return fail('UNSUPPORTED')
    if c['unit']!=unit:return fail('UNIT_MISMATCH')
    if not equal(v,c['expected']):return fail('VALUE_MISMATCH')
    refs=[dict(id=x['id'],run_id=x['run_id'],label=x['label'],digest=digest(x)) for x in [a]+([b] if b else [])]
    # Statement constructed from the checked operation and authoritative metadata; no caller prose.
    phrase={'value':'value','delta':'signed difference A minus B','percent_cost_change':'percent cost change (A relative to B)','dominates':'A dominates B'}[c['op']]
    who='; '.join(f'{side}: {json.dumps(x["label"],ensure_ascii=False)} [{x["id"]}; {x["run_id"]}]' for side,x in zip(('A','B'),refs))
    if c['op']=='dominates':metric=f'{a["quality_metric"]} and {a["cost_metric"]}'
    else:metric=a['quality_metric'] if c['axis']=='quality' else a['cost_metric']
    rendered=f'Within {a["family"]}, {who}. {phrase} ({metric}) = {json.dumps(v)} {unit}. Scope: {a["boundary"]}'
    return dict(status='VALID',rendered=rendered,source_refs=refs,computed=v,unit=unit,scope_digest=c['scope_digest'])
def numeric_only(c,points):
    try:v,_=calculate(c['op'],c['axis'],points[c['a']],points[c['b']] if c['b'] is not None else None)
    except (ValueError,TypeError,KeyError,OverflowError):return False
    return equal(v,c['expected'])
def main():
    p=argparse.ArgumentParser();p.add_argument('points',type=pathlib.Path);p.add_argument('claims',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('--book',type=pathlib.Path);a=p.parse_args()
    source=load_points(a.points);claims=json.loads(a.claims.read_text())
    receipts=[compile_claim(c,source) for c in claims]
    a.output.write_text(json.dumps(receipts,indent=2)+'\n')
    if a.book:a.book.write_text('# Verified research claims\n\n'+''.join('- '+r['rendered']+'\n' for r in receipts if r['status']=='VALID'))
if __name__=='__main__':main()
