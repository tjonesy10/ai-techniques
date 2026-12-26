"""Independent source formula, candidate enumeration, pair rank and arithmetic audit."""
import argparse,collections,copy,gzip,hashlib,json,math,pathlib,resource,time,zipfile
from fractions import Fraction
from .x177_audit import independent
from .x176_audit import tree_items
from .x178_audit import number
from .x172_run import toks,TOK,STOP
from .x176_run import question_text
def bm(question,items):
    words=set(toks(question));docs=[toks(t) for _,_,t in items];count=len(docs);freq={w:sum(w in ds for ds in docs) for w in words};avg=sum(map(len,docs))/max(1,count) or 1
    return [round(sum(math.log1p((count-freq[w]+.5)/(freq[w]+.5))*2.5*d.count(w)/(d.count(w)+1.5*(.25+.75*len(d)/avg)) for w in sorted(words) if w in d),8) for d in docs]
def paths(t):
    maps=[]
    for field,index in [('left_root',0),('top_root',1)]:
        seen=collections.defaultdict(list);stack=[(t[field],())]
        while stack:
            node,parent=stack.pop();c=(node['row_index'],node['column_index'])
            if min(c)>=0:parent=parent+(c,);seen[c[index]].append(parent)
            stack.extend((child,parent) for child in node['children'])
        maps.append({k:min(v,key=lambda p:(-len(p),p)) for k,v in seen.items()})
    return maps
def audit(q,t,row):
    assert row['id']==q['id'];probs=row['probs'];assert set(probs)=={'-','/','OTHER'} and all(0<=v<=1 for v in probs.values()) and abs(sum(probs.values())-1)<1e-8
    op=sorted(('-','/'),key=lambda x:(-probs[x],x))[0];gate=sorted(probs,key=lambda x:(-probs[x],x))[0]!='OTHER' and probs[op]>=.7
    assert row['op']==op and row['gate']==gate
    coords=[];vals=[]
    for i,tr in enumerate(t['texts']):
        for j,v in enumerate(tr):
            nv=number(v)
            if nv is not None:coords.append((i,j));vals.append(nv)
    assert list(map(tuple,row['coords']))==coords
    question=question_text(q['question']);items=tree_items(t,coords);rank=bm(question,items)
    assert row['bm']==rank
    top=sorted(range(len(coords)),key=lambda i:(-rank[i],coords[i]))[:20];assert top==row['top']
    pairs=[(i,j) for i in top for j in top if i!=j and (op!='/' or vals[j]!=0)]
    assert len(pairs)==row['pair_count']
    rp,cp=paths(t);tab=t['texts'];Q=set(TOK.findall(question.lower()))-STOP;pt={}
    for i in top:
        r,c=coords[i];pos=rp.get(r,((r,0),))+cp.get(c,((0,c),))
        pt[i]=set(TOK.findall(' '.join(str(tab[x][y]) for x,y in pos if (x,y)!=(r,c) and y<len(tab[x])).lower()))-STOP
    un=[len(Q&(pt[i]|pt[j])) for i,j in pairs];assert row['union']==un
    def make(ij):
        if ij is None:return None
        i,j=ij
        if i==j or (op=='/' and vals[j]==0):return None
        ans=vals[i]-vals[j] if op=='-' else vals[i]/vals[j]
        return dict(op=op,coords=[list(coords[i]),list(coords[j])],value=str(ans))
    num=ori=None
    if len(top)>=2:
        idx=sorted(top[:2],key=lambda j:(-vals[j],coords[j]));num=make(idx);canon=sorted(top[:2],key=lambda j:coords[j]);assert 0<=row['orientation']<=1;ori=make(canon if row['orientation']>=.5 else canon[::-1])
    else:assert row['orientation'] is None
    simple=[k for k,(i,j) in enumerate(pairs) if (-vals[i],coords[i])<(-vals[j],coords[j])]
    base=None
    if simple:
        k=max(simple,key=lambda k:(un[k],round(rank[pairs[k][0]]+rank[pairs[k][1]],8),tuple(-x for x in coords[pairs[k][0]]),tuple(-x for x in coords[pairs[k][1]])));base=make(pairs[k])
    learned={};ordering={}
    for kind in ('lr','boost'):
        s=row[kind];assert len(s)==len(pairs) and all(0<=v<=1 for v in s)
        ordering[kind]=sorted(range(len(s)),key=lambda k:(-s[k],coords[pairs[k][0]],coords[pairs[k][1]]))
        learned[kind]=make(pairs[ordering[kind][0]]) if s else None
    b=ordering['boost'];s=row['boost'];sel=len(b)>1 and s[b[0]]>=.8 and round(s[b[0]]-s[b[1]],10)>=.2
    forced=dict(tree_numeric=num,tree_orientation=ori,union=base,joint_lr=learned['lr'],joint_boost=learned['boost']);actual={k:v if gate else None for k,v in forced.items()};actual['selective']=learned['boost'] if gate and sel else None
    assert forced==row['forced'] and actual==row['actual']
    return coords,top,op,gate,forced,actual,items,pairs
def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());rows=json.loads(raw);qtest=[json.loads(s) for s in (a.hitab/'test_samples_qualitycheck.jsonl').read_text().splitlines()];qtrain=[json.loads(s) for s in (a.hitab/'train_samples.jsonl').read_text().splitlines()]
    assert len(rows)==len(qtest)==1584 and len({r['id'] for r in rows})==len(rows) and not({q['table_id'] for q in qtrain}&{q['table_id'] for q in qtest})
    times=[json.loads((p/'timing.json').read_text()) for p in (a.first,a.repeat)];assert times[0]['model_sha256']==times[1]['model_sha256']
    cnt=collections.Counter();metrics=collections.defaultdict(collections.Counter);operator=collections.Counter();cost=collections.Counter();corruptions=0;train_classes=collections.Counter()
    with zipfile.ZipFile(a.hitab/'tables.zip') as z:
        for q in qtrain:
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));x,k=independent(q,t);train_classes['OTHER' if x is None else x[1]]+=1
        for q,row in zip(qtest,rows):
            assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));x,status=independent(q,t);cnt[status]+=1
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
