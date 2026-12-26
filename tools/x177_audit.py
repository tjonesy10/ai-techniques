"""Independent formula-order evaluator and symmetry/corruption audit."""
import argparse, ast, collections, copy, gzip, hashlib, json, pathlib, re, zipfile
from decimal import Decimal,InvalidOperation
from fractions import Fraction
from .x176_run import question_text
from . import x177_run as candidate
def independent(q,t):
    fs=q['answer_formulas']
    if len(fs)!=1:return None,'not_single_formula'
    if not isinstance(fs[0],str):return None,'unsupported_formula'
    f=fs[0].strip()
    if not f.startswith('='):return None,'unsupported_formula'
    f=f[1:].strip()
    if f.startswith('(') and f.endswith(')'):f=f[1:-1].strip()
    parts=re.split(r'([-/])',f)
    if len(parts)!=3 or any(not re.fullmatch(r'\$?[a-zA-Z]+\$?\d+',x.strip()) for x in (parts[0],parts[2])):return None,'unsupported_formula'
    op=parts[1]; cs=[];vs=[]
    for arg in (parts[0],parts[2]):
        ref=arg.strip().replace('$','').upper();s=q['reference_cells_map'].get(ref,'')
        if not re.fullmatch(r'\(\s*\d+\s*,\s*\d+\s*\)',s):return None,'missing_reference'
        r,c=ast.literal_eval(s)
        if r>=len(t['texts']) or c>=len(t['texts'][r]) or not str(t['texts'][r][c]).strip():return None,'missing_cell'
        text=str(t['texts'][r][c]).strip().replace(',','');percent=text.endswith('%');value=text[:-1] if percent else text
        if not re.fullmatch(r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)',value):return None,'unsupported_numeric'
        try:v=Fraction(Decimal(value))/(100 if percent else 1)
        except (InvalidOperation,ValueError):return None,'unsupported_numeric'
        cs.append((r,c));vs.append(v)
    if cs[0]==cs[1]:return None,'duplicate_coordinate'
    if op=='/' and vs[1]==0:return None,'zero_denominator'
    return (tuple(cs),op,vs),'eligible'
def verify(q,t,row):
    x,status=independent(q,t);assert row['id']==q['id'] and row['status']==status
    if x is None:assert set(row)=={'id','status'};return None
    ordered,op,vs=x;coords=tuple(sorted(ordered));assert tuple(map(tuple,row['coords']))==coords and row['op']==op
    inp=candidate.input_pair(question_text(q['question']),t,coords,op)
    a,b=row['p'];assert 0<=a<=1 and 0<=b<=1
    s=row['s'];assert abs(s-(a+1-b)/2)<1e-9
    rev=(b+1-a)/2;assert abs(s+rev-1)<1e-9
    # Decide same actual coordinate from either presentation (canonical tie convention).
    assert (int(s<.5) if s!=.5 else 0)==(1-int(rev<.5) if abs(rev-.5)>1e-10 else 0)
    d=row['decisions'];assert d=={**candidate.baselines(inp),'learned':int(s<.5),'selective':int(s<.5) if max(s,1-s)>=.8 else None}
    y=coords.index(ordered[0]);different=(vs[0]!=vs[1] if op=='-' else vs[0]==0 or vs[0]/vs[1]!=vs[1]/vs[0])
    return y,d,different,op
def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
    blob=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert blob==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());rows=json.loads(blob);qtest=[json.loads(s) for s in (a.hitab/'test_samples_qualitycheck.jsonl').read_text().splitlines()];qtrain=[json.loads(s) for s in (a.hitab/'train_samples.jsonl').read_text().splitlines()]
    assert len(rows)==len(qtest)==1584 and not({q['table_id'] for q in qtrain}&{q['table_id'] for q in qtest})
    assert len({r['id'] for r in rows})==len(rows)
    timing=[json.loads((x/'timing.json').read_text()) for x in (a.first,a.repeat)];assert timing[0]['model_sha256']==timing[1]['model_sha256']
    counts={k:collections.Counter() for k in ('train','test')};m=collections.defaultdict(collections.Counter);corruptions=0
    with zipfile.ZipFile(a.hitab/'tables.zip') as z:
        for q in qtrain:
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));_,k=independent(q,t);counts['train'][k]+=1
        for q,row in zip(qtest,rows):
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));r=verify(q,t,row);counts['test'][row['status']]+=1
            if r is None:continue
            y,d,different,op=r
            if not corruptions:
                for i in range(6):
                    x=copy.deepcopy(row)
                    if i==0:x['id']='wrong'
                    elif i==1:x['coords'][0][0]=-1
                    elif i==2:x['op']='*'
                    elif i==3:x['p'][0]=2
                    elif i==4:x['s']=2
                    else:x['decisions']['learned']=1-x['decisions']['learned']
                    try:verify(q,t,x)
                    except AssertionError:corruptions+=1
                    else:raise AssertionError('corruption accepted')
            for name,j in d.items():
                for g in ('all',q['table_source'],op,'numeric_distinct' if different else 'numeric_equal'):
                    m[name,g].update(dict(n=1,accepted=int(j is not None),correct=int(j==y),wrong=int(j is not None and j!=y),wrong_numeric_distinct=int(j is not None and j!=y and different)))
    assert dict(counts['train'])==timing[0]['census']['train'] and dict(counts['test'])==timing[0]['census']['test'] and corruptions==6
    result={'census':{k:dict(v) for k,v in counts.items()},'repeat_exact':True,'corruptions_rejected':corruptions,'source_formula_checks':len(qtrain)+len(qtest),'receipt_sha256':hashlib.sha256(blob).hexdigest(),'metrics':{}}
    for (policy,g),v in m.items():result['metrics'].setdefault(policy,{})[g]={**v,'coverage':v['accepted']/v['n'],'precision':v['correct']/v['accepted'] if v['accepted'] else None}
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(result['census']);print({k:v['all'] for k,v in result['metrics'].items()})
if __name__=='__main__':main()
