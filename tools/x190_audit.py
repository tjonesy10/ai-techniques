"""Independent value-to-unique-cell FinQA target adapter and audit."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,resource,time,zipfile
from fractions import Fraction
from .x177_audit import independent
from .x176_audit import tree_items
from .x178_audit import number
from .x172_run import toks,TOK,STOP
from .x176_run import question_text
import re
from .x189_audit import audit
def adapt(table):
    return {'texts':table,'left_root':{'row_index':-1,'column_index':-1,'children':[]},'top_root':{'row_index':-1,'column_index':-1,'children':[]},'top_header_rows_num':1,'left_header_columns_num':1}
def infer_target(q,t):
    qa=q['qa'];m=re.fullmatch(r'\s*(subtract|divide)\(\s*([^,]+),\s*([^,]+)\)\s*',qa['program'])
    if not m:return None,'unsupported_program'
    op='-' if m[1]=='subtract' else '/';vals=[number(m[2]),number(m[3])]
    if any(v is None for v in vals):return None,'unsupported_operand'
    if vals[0]==vals[1]:return None,'same_value'
    if op=='/' and vals[1]==0:return None,'zero_divisor'
    tags=list(qa['gold_inds'])
    if not tags or any(not re.fullmatch(r'table_\d+',x) for x in tags):return None,'not_table_only'
    rows={int(x.split('_')[1]) for x in tags}
    found=[]
    for v in vals:
        cc=[(i,j) for i,row in enumerate(t['texts']) for j,cell in enumerate(row) if number(cell)==v]
        if len(cc)!=1:return None,'nonunique_or_absent'
        i,j=cc[0]
        if i==0 or j==0:return None,'header_operand'
        if i not in rows:return None,'not_gold_row'
        found.append(cc[0])
    return (tuple(found),op,vals),'eligible'
def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('finqa',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());rows=json.loads(raw);qtest=json.loads((a.finqa/'test.json').read_text());qtrain=[json.loads(s) for s in (a.hitab/'train_samples.jsonl').read_text().splitlines()]
    assert len(rows)==len(qtest)==1147 and len({r['id'] for r in rows})==len(rows)
    times=[json.loads((p/'timing.json').read_text()) for p in (a.first,a.repeat)];assert times[0]['model_sha256']==times[1]['model_sha256']==json.loads((pathlib.Path(__file__).resolve().parents[1]/'runs/X190-heldout-001/source-manifest.json').read_text())['x189_model_hashes']
    cnt=collections.Counter();metrics=collections.defaultdict(collections.Counter);operator=collections.Counter();cost=collections.Counter();corruptions=0;train_classes=collections.Counter()
    with zipfile.ZipFile(a.hitab/'tables.zip') as z:
        for q in qtrain:
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));x,k=independent(q,t);train_classes['OTHER' if x is None else x[1]]+=1
        for q,row in zip(qtest,rows):
            assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
            t=adapt(q['table']);x,status=infer_target(q,t);cnt[status]+=1;q={'id':q['id'],'question':q['qa']['question']}
            coords,top,op,gate,forced,actual,items,pairs=audit(q,t,row)
            if not corruptions and forced['joint_boost'] is not None:
                for i in range(6):
                    v=copy.deepcopy(row)
                    if i==0:v['id']='wrong'
                    elif i==1:v['coords'][0]=[-1,-1]
                    elif i==2:v['probs']['OTHER']=2
                    elif i==3:v['pair_count']+=1
                    elif i==4:v['forced']['joint_boost']['value']='-999999999999999999999'
                    else:v['boost'][0]=2
                    try:audit(q,t,v)
                    except AssertionError:corruptions+=1
                    else:raise AssertionError('corruption accepted')
            cost.update(numeric_candidates=len(coords),valid_pair_candidates=len(pairs),question_count=1)
            operator.update(eligible=int(x is not None),eligible_op_correct=int(x is not None and x[1]==op),eligible_gate=int(x is not None and gate),other_gate=int(x is None and gate),other=int(x is None))
            if x is not None:
                target=x[0];available=set(target)<={coords[i] for i in top};operator.update(top_both=int(available),pair_exact_op_available=int(x[1]==op and any((coords[i],coords[j])==target for i,j in pairs)))
            texts={i[:2]:i[2] for i in items}
            for stage,values in [('forced',forced),('actual',actual)]:
                for arm,v in values.items():
                    matched=arithmetic=operand_set=opmatch=False
                    if x is not None and v is not None:
                        ordered,expected_op,nums=x;cs=tuple(map(tuple,v['coords']));opmatch=v['op']==expected_op
                        matched=cs==ordered and opmatch;operand_set=set(cs)==set(ordered);target=nums[0]-nums[1] if expected_op=='-' else nums[0]/nums[1];arithmetic=Fraction(v['value'])==target
                    accepted=v is not None
                    for g in ('all','eligible' if x is not None else 'other')+(('op'+x[1],) if x is not None else ()):
                        d=metrics[(stage,arm,g)];d.update(n=1,accepted=int(accepted),exact=int(matched),arithmetic_equal=int(arithmetic),operand_set=int(operand_set),op_correct=int(opmatch),wrong_accepted=int(accepted and not matched),selected_bytes=sum(len(texts[tuple(c)].encode()) for c in v['coords']) if accepted else 0)
    assert corruptions==6 and dict(train_classes)==times[0]['train_classes']
    out=dict(census=dict(cnt),train_classes=dict(train_classes),operator=dict(operator),candidate_cost=dict(cost),receipt_sha256=hashlib.sha256(raw).hexdigest(),repeat_exact=True,corruptions_rejected=corruptions,source_formula_checks=len(qtrain)+len(qtest),metrics={},audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    for (stage,arm,g),d in metrics.items():out['metrics'].setdefault(stage,{}).setdefault(arm,{})[g]={**d,'coverage':d['accepted']/d['n'],'exact_precision':d['exact']/d['accepted'] if d['accepted'] else None,'exact_rate':d['exact']/d['n']}
    f=out['metrics']['forced'];sel=out['metrics']['actual']['selective'];a0=f['joint_boost']['eligible'];baseline=max(f[k]['eligible']['exact_rate'] for k in ('tree_numeric','tree_orientation','union'))
    gates=dict(forced_min=a0['exact_rate']>=.2,forced_gain=a0['exact_rate']>=baseline+.05,precision=(sel['all']['exact_precision'] or 0)>=.9,coverage=sel['eligible']['coverage']>=.2,unsupported_reject=1-sel['other']['coverage']>=.95);out.update(gates=gates,gate_pass=all(gates.values()))
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(out['census'],out['operator'],out['candidate_cost'],gates)
if __name__=='__main__':main()
