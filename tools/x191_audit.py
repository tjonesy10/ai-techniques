"""Independent trim, dev calibration, heldout source ranking and frozen comparison."""
import argparse,collections,copy,gzip,hashlib,itertools,json,math,pathlib,resource,time,zipfile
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
def rawhash(row):return sha(json.dumps(row['table'],sort_keys=True).encode())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def calibrated(row,thresholds):
    if thresholds is None:return None
    p,score,margin=thresholds
    prob=row['probs'];op=row['op'];ss=sorted(row['boost'],reverse=True)
    if max(prob,key=lambda k:(prob[k],tuple(-ord(v) for v in k)))=='OTHER' or prob[op]<p or len(ss)<2:return None
    return row['forced']['joint_boost'] if ss[0]>=score and round(ss[0]-ss[1],10)>=margin else None
def choose(dev_rows,dev):
    targets=[infer_target(q,adapt(q['table']))[0] for q in dev]
    candidates=[]
    for p in (.4,.55,.7,.85):
        for s in (.3,.5,.7,.8):
            for m in (0.,.05,.1,.2):
                outcomes=[(g,calibrated(row,(p,s,m))) for g,row in zip(targets,dev_rows)]
                n=sum(v is not None for g,v in outcomes);c=sum(v is not None and g is not None and v['op']==g[1] and tuple(map(tuple,v['coords']))==g[0] for g,v in outcomes)
                if n>=10 and c/n>=.90:candidates.append((c,n-c,p,s,m,n))
    if not candidates:return dict(thresholds=None,dev_accepted=0,dev_correct=0,qualified=0)
    c,wrong,p,s,m,n=sorted(candidates,key=lambda r:(-r[0],r[1],r[2],r[3],r[4]))[0]
    return dict(thresholds=[p,s,m],dev_accepted=n,dev_correct=c,qualified=len(candidates))
def main():
    p=argparse.ArgumentParser();p.add_argument('finqa',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('frozen',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());rows=json.loads(raw)
    devraw=gzip.decompress((a.first/'dev.json.gz').read_bytes());assert devraw==gzip.decompress((a.repeat/'dev.json.gz').read_bytes());devrows=json.loads(devraw)
    frozenraw=gzip.decompress((a.frozen/'receipts.json.gz').read_bytes());previous=json.loads((pathlib.Path(__file__).resolve().parents[1]/'runs/X190-heldout-001/audit.json').read_text());assert sha(frozenraw)==previous['receipt_sha256'];frozenrows=json.loads(frozenraw)
    qtrain0,qdev0,qtest=[json.loads((a.finqa/(s+'.json')).read_text()) for s in ('train','dev','test')]
    ht={rawhash(q) for q in qtest};hd={rawhash(q) for q in qdev0};qtrain=[q for q in qtrain0 if rawhash(q) not in ht|hd];qdev=[q for q in qdev0 if rawhash(q) not in ht]
    assert len(qtest)==len(rows)==len(frozenrows)==1147 and len(qdev)==len(devrows) and len({r['id'] for r in rows})==len(rows)
    times=[json.loads((p/'timing.json').read_text()) for p in (a.first,a.repeat)];assert times[0]['model_sha256']==times[1]['model_sha256'] and times[0]['train_retained']==len(qtrain) and times[0]['dev_retained']==len(qdev)
    cal=choose(devrows,qdev);assert cal==json.loads((a.first/'calibration.json').read_text())==json.loads((a.repeat/'calibration.json').read_text())
    for q,row in zip(qdev,devrows):audit(dict(id=q['id'],question=q['qa']['question']),adapt(q['table']),row)
    cnt=collections.Counter();metrics=collections.defaultdict(collections.Counter);operator=collections.Counter();cost=collections.Counter();corruptions=0;train_classes=collections.Counter()
    for q in qtrain:
        t=adapt(q['table']);x,k=infer_target(q,t);train_classes['OTHER' if x is None else x[1]]+=1
    for q,row,frow in zip(qtest,rows,frozenrows):
        assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
        t=adapt(q['table']);x,status=infer_target(q,t);cnt[status]+=1;q={'id':q['id'],'question':q['qa']['question']}
        check=dict(row,actual={k:v for k,v in row['actual'].items() if k!='calibrated'});coords,top,op,gate,forced,actual,items,pairs=audit(q,t,check)
        assert row['actual']['calibrated']==calibrated(row,cal['thresholds']);actual['calibrated']=row['actual']['calibrated']
        _,_,fop,fgate,ff,fa,_,_=audit(q,t,frow)
        forced['frozen_boost']=ff['joint_boost'];actual['frozen_boost']=fa['joint_boost']
        if not corruptions and forced['joint_boost'] is not None:
            for i in range(6):
                v=copy.deepcopy(check)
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
    out=dict(dev_count=len(qdev),train_count=len(qtrain),calibration=cal,frozen_receipt_sha256=sha(frozenraw),census=dict(cnt),train_classes=dict(train_classes),operator=dict(operator),candidate_cost=dict(cost),receipt_sha256=hashlib.sha256(raw).hexdigest(),repeat_exact=True,corruptions_rejected=corruptions,source_formula_checks=len(qtrain)+len(qtest),metrics={},audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    for (stage,arm,g),d in metrics.items():out['metrics'].setdefault(stage,{}).setdefault(arm,{})[g]={**d,'coverage':d['accepted']/d['n'],'exact_precision':d['exact']/d['accepted'] if d['accepted'] else None,'exact_rate':d['exact']/d['n']}
    f=out['metrics']['forced'];sel=out['metrics']['actual']['calibrated'];a0=f['joint_boost']['eligible'];frozen=f['frozen_boost']['eligible']['exact_rate']
    gates=dict(forced_min=a0['exact_rate']>=.2,forced_gain=a0['exact_rate']>=frozen+.05,intent_coverage=operator['eligible_gate']/operator['eligible']>=.2,intent_reject=1-operator['other_gate']/operator['other']>=.95,precision=(sel['all']['exact_precision'] or 0)>=.9,coverage=sel['eligible']['coverage']>=.2,unsupported_reject=1-sel['other']['coverage']>=.95);out.update(gates=gates,gate_pass=all(gates.values()))
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(out['census'],out['operator'],out['candidate_cost'],gates)
if __name__=='__main__':main()
