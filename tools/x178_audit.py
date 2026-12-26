"""Independent source formula, candidate/pair rank, exact arithmetic and gate auditor."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,re,zipfile
from decimal import Decimal,InvalidOperation
from fractions import Fraction
from .x177_audit import independent
from .x176_audit import tree_items,bm25
from .x176_run import question_text

def number(v):
    s=str(v).strip().replace(',','');pct=s.endswith('%');s=s[:-1] if pct else s
    if not re.fullmatch(r'[-+]?(?:\d+(?:\.\d*)?|\.\d+)',s):return None
    try:return Fraction(Decimal(s))/(100 if pct else 1)
    except (ValueError,InvalidOperation):return None

def audit(q,t,row):
    assert row['id']==q['id'];probs=row['probs'];assert set(probs)=={'-','/','OTHER'} and all(0<=v<=1 for v in probs.values()) and abs(sum(probs.values())-1)<1e-8
    op=sorted(('-','/'),key=lambda x:(-probs[x],x))[0];gate=sorted(probs,key=lambda x:(-probs[x],x))[0]!='OTHER' and probs[op]>=.7
    assert row['op']==op and row['gate']==gate
    coords=[];vals=[]
    for i,tr in enumerate(t['texts']):
        for j,v in enumerate(tr):
            nv=number(v)
            if nv is not None:coords.append((i,j));vals.append(nv)
    assert list(map(tuple,row['coords']))==coords and len(row['bm'])==len(coords)
    items=tree_items(t,coords);expected=bm25(question_text(q['question']),items)[:2]
    assert sorted([[i,j,v] for (i,j),v in zip(coords,row['bm'])],key=lambda r:(-r[2],r[0],r[1]))[:2]==expected
    n=len(coords);p1=row['role1'];p2=row['role2'];assert len(p1)==len(p2)==n and all(0<=s<=1 for s in p1+p2)
    pair_indices=[coords.index(tuple(r[:2])) for r in expected]
    def make(ij):
        if ij is None:return None
        i,j=ij
        if i==j or op=='/' and vals[j]==0:return None
        ans=vals[i]-vals[j] if op=='-' else vals[i]/vals[j]
        return dict(op=op,coords=[list(coords[i]),list(coords[j])],value=str(ans))
    num=ori=None
    if len(pair_indices)==2:
        idx=sorted(pair_indices,key=lambda j:(-vals[j],coords[j]));num=make(idx)
        assert 0<=row['orientation']<=1;canonical=sorted(pair_indices,key=lambda j:coords[j]);ori=make(canonical if row['orientation']>=.5 else canonical[::-1])
    else:assert row['orientation'] is None
    i1=sorted(range(n),key=lambda i:(-p1[i],coords[i]))[:10];i2=sorted(range(n),key=lambda i:(-p2[i],coords[i]))[:10]
    pairs=[(round(math.log(max(p1[i],1e-12))+math.log(max(p2[j],1e-12)),10),i,j) for i in i1 for j in i2 if i!=j and (op!='/' or vals[j]!=0)]
    pairs.sort(key=lambda x:(-x[0],coords[x[1]],coords[x[2]]));assert len(pairs)==row['pair_count']
    role=None;select=False
    if pairs:
        s,i,j=pairs[0];role=make((i,j));select=len(pairs)>1 and p1[i]>=.8 and p2[j]>=.8 and s-pairs[1][0]>=.5
    forced=dict(tree_numeric=num,tree_orientation=ori,roles=role);actual={k:v if gate else None for k,v in forced.items()};actual['selective']=role if gate and select else None
    assert forced==row['forced'] and actual==row['actual']
    return coords,op,gate,forced,actual,items

def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());rows=json.loads(raw);qtest=[json.loads(s) for s in (a.hitab/'test_samples_qualitycheck.jsonl').read_text().splitlines()];qtrain=[json.loads(s) for s in (a.hitab/'train_samples.jsonl').read_text().splitlines()]
    assert len(rows)==len(qtest)==1584 and len({r['id'] for r in rows})==len(rows) and not({q['table_id'] for q in qtrain}&{q['table_id'] for q in qtest})
    times=[json.loads((p/'timing.json').read_text()) for p in (a.first,a.repeat)];assert times[0]['model_sha256']==times[1]['model_sha256']
    cnt=collections.Counter();metrics=collections.defaultdict(collections.Counter);operator=collections.Counter();cost=collections.Counter();corruptions=0;train_classes=collections.Counter()
    with zipfile.ZipFile(a.hitab/'tables.zip') as z:
        for q in qtrain:
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));x,k=independent(q,t);train_classes['OTHER' if x is None else x[1]]+=1
        for q,row in zip(qtest,rows):
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));x,status=independent(q,t);cnt[status]+=1
            coords,op,gate,forced,actual,items=audit(q,t,row)
            if not corruptions and forced['roles'] is not None:
                for i in range(6):
                    v=copy.deepcopy(row)
                    if i==0:v['id']='wrong'
                    elif i==1:v['coords'][0]=[-1,-1]
                    elif i==2:v['probs']['OTHER']=2
                    elif i==3:v['pair_count']+=1
                    elif i==4:v['forced']['roles']['value']='-999999999999999999999'
                    else:v['gate']=not v['gate']
                    try:audit(q,t,v)
                    except AssertionError:corruptions+=1
                    else:raise AssertionError('corruption accepted')
            cost.update(numeric_candidates=len(coords),valid_pair_candidates=row['pair_count'],question_count=1)
            operator.update(eligible=int(x is not None),eligible_op_correct=int(x is not None and x[1]==op),eligible_gate=int(x is not None and gate),other_gate=int(x is None and gate),other=int(x is None))
            texts={i[:2]:i[2] for i in items}
            for stage,values in [('forced',forced),('actual',actual)]:
                for arm,v in values.items():
                    matched=arithmetic=operand_set=False;opmatch=False
                    if x is not None and v is not None:
                        ordered,expected_op,nums=x;cs=tuple(map(tuple,v['coords']));opmatch=v['op']==expected_op
                        matched=cs==ordered and opmatch;operand_set=set(cs)==set(ordered)
                        target=nums[0]-nums[1] if expected_op=='-' else nums[0]/nums[1];arithmetic=Fraction(v['value'])==target
                    accepted=v is not None
                    for g in ('all','eligible' if x is not None else 'other'):
                        d=metrics[(stage,arm,g)];d.update(n=1,accepted=int(accepted),exact=int(matched),arithmetic_equal=int(arithmetic),operand_set=int(operand_set),op_correct=int(opmatch),wrong_accepted=int(accepted and not matched),selected_bytes=sum(len(texts[tuple(c)].encode()) for c in v['coords']) if accepted else 0)
    assert corruptions==6 and dict(train_classes)==times[0]['train_class_counts']
    out=dict(census=dict(cnt),train_classes=dict(train_classes),operator=dict(operator),candidate_cost=dict(cost),receipt_sha256=hashlib.sha256(raw).hexdigest(),repeat_exact=True,corruptions_rejected=corruptions,source_formula_checks=len(qtrain)+len(qtest),metrics={})
    for (stage,arm,g),d in metrics.items():out['metrics'].setdefault(stage,{}).setdefault(arm,{})[g]={**d,'coverage':d['accepted']/d['n'],'exact_precision':d['exact']/d['accepted'] if d['accepted'] else None,'exact_rate':d['exact']/d['n']}
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(out['census'],out['operator'],out['candidate_cost']);print(out['metrics'])
if __name__=='__main__':main()
