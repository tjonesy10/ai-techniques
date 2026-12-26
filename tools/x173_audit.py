"""Independent source-map/budget/metric audit; reuses earlier independent BM25 scorer."""
import sys,pathlib,json,collections,gzip,hashlib,math,copy
from . import x172_audit as a
OUT=pathlib.Path(__file__).resolve().parents[1]/'runs/X173-heldout-001'
def sha(x):return hashlib.sha256(x).hexdigest()
def adapt(x,q):
    para=sorted(x['paragraphs'],key=lambda p:p['order'])
    return dict(id=q['uid'],qa={'question':q['question']},pre_text=[p['text'] for p in para],post_text=[],table=x['table']['table']),para
def gold_map(x,q,para):
    order={p['order']:(i,p['text']) for i,p in enumerate(para)}
    table=x['table']['table'];ids=set();invalid=False
    for m in q['mappings']:
        if not isinstance(m,dict) or len(m)!=1:invalid=True;continue
        k,coord=next(iter(m.items()))
        if not isinstance(coord,list) or len(coord)!=2 or any(not isinstance(v,int) for v in coord):invalid=True;continue
        v,w=coord
        if k=='table':
            if not (0<=v<len(table) and 0<=w<len(table[v])):invalid=True;continue
            ids.add('table_'+str(v))
        elif k.startswith('paragraph_') and k[10:].isdigit():
            pos=order.get(int(k[10:]))
            if pos is None or not 0<=v<=w<=len(pos[1]):invalid=True;continue
            ids.add('text_'+str(pos[0]))
        else:invalid=True
    return ids,invalid,not q['mappings']
def rank_fusion(bm,lr):
    one=a.order(bm);two=a.order(lr)
    scores={i:1/(61+r) for r,i in enumerate(one)}
    for r,i in enumerate(two):scores[i]+=1/(61+r)
    return sorted(scores,key=lambda i:(-scores[i],i))
def choose_balance(order,ntext):
    quota={0:2,1:2};chosen=[];remaining=[]
    for i in order:
        t=int(i>=ntext)
        if quota[t]:chosen.append(i);quota[t]-=1
        else:remaining.append(i)
    chosen+=remaining[:max(0,5-len(chosen))]
    return [i for i in order if i in chosen]
def check(z,para,r):
    entries=a.candidates(z);n=len(entries);ntext=len(para)
    assert z['id']==r['id'] and len(r['learned'])==len(r['bm25'])==n
    assert all(math.isfinite(v) and 0<=v<=1 for v in r['learned']) and all(math.isfinite(v) and v>=0 for v in r['bm25'])
    exp=a.independently_score(z['qa']['question'],entries)
    assert all(abs(i-j)<=1.1e-8 for i,j in zip(exp,r['bm25']))
    br=a.order(r['bm25']);lr=a.order(r['learned']);fr=rank_fusion(r['bm25'],r['learned']);bal=choose_balance(fr,ntext)
    assert r['bm_rank']==br[:8] and r['learned_rank']==lr[:8] and r['fusion_rank']==fr[:8] and r['balanced5']==bal
    return entries,{'bm25':br,'learned':lr,'fusion':fr,'balanced':bal}
def main():
    root=pathlib.Path(sys.argv[1]);pin=json.loads((OUT/'source-manifest.json').read_text())
    for k,d in pin['hashes'].items():assert sha((root/k).read_bytes())==d
    data=json.loads((root/'tatqa_dataset_test_gold.json').read_text());dev=json.loads((root/'tatqa_dataset_dev.json').read_text())
    assert len(data)==277 and len(dev)==278
    assert not({x['table']['uid'] for x in data}&{x['table']['uid'] for x in dev})
    first=gzip.decompress((OUT/'receipts.json.gz').read_bytes());second=gzip.decompress((OUT/'repeat.json.gz').read_bytes());assert first==second
    rows=json.loads(first);assert len(rows)==1663 and len({r['id'] for r in rows})==1663
    byid={r['id']:r for r in rows};policies=[f'{arm}@{k}' for arm in ('bm25','learned','fusion') for k in (1,3,5,8)]+['balanced@5'];metrics={p:collections.defaultdict(a.accumulator) for p in policies}
    invalid=collections.Counter();saved=None;map_types=collections.Counter()
    for x in data:
        for q in x['questions']:
            z,para=adapt(x,q);r=byid[q['uid']];entries,ranks=check(z,para,r);gold,bad,empty=gold_map(x,q,para)
            if bad:invalid['invalid_mapping']+=1
            if empty:invalid['empty_mapping']+=1
            st=q['answer_from'];types=tuple(sorted({i.split('_')[0] for i in gold}));map_types[st+'->'+','.join(types)]+=1;ids=list(entries)
            for p in policies:
                arm,k=p.split('@');chosen=[ids[i] for i in ranks[arm][:int(k)]]
                counts=dict(n=1,complete=int(not bad and not empty and bool(gold) and gold<=set(chosen)),gold_items=len(gold),retrieved_gold=len(gold&set(chosen)),items=len(chosen),selected_bytes=sum(len(entries[i].encode()) for i in chosen))
                for label in ('all',st):
                    m=metrics[p][label]
                    for k,v in counts.items():m[k]+=v
            if saved is None and len(entries)>=5:saved=(z,para,r)
    for p,types in metrics.items():
        for st,m in types.items():
            m['complete_rate']=m['complete']/m['n'];m['micro_recall']=m['retrieved_gold']/m['gold_items'] if m['gold_items'] else None
    controls=[];z,para,r=saved
    for key in ('id','bm25','learned','bm_rank','fusion_rank','balanced5'):
        bad=copy.deepcopy(r)
        if key=='id':bad[key]+='x'
        elif key=='bm25':bad[key][0]+=1
        elif key=='learned':bad[key][0]=2
        else:bad[key][0]=-1
        try:check(z,para,bad)
        except AssertionError:controls.append(key)
    assert len(controls)==6
    b0=metrics['bm25@5']['all'];l=metrics['learned@5']['all'];assert b0['items']==l['items']==metrics['balanced@5']['all']['items']
    gates=dict(gain=l['complete_rate']-b0['complete_rate']>=.03,bytes=l['selected_bytes']<=1.25*b0['selected_bytes'],repeat=True,corruptions=True)
    result=dict(metrics={k:dict(v) for k,v in metrics.items()},invalid=dict(invalid),map_source_strata=dict(map_types),gates=gates,passed=all(gates.values()),corruptions_rejected=len(controls),question_records=len(rows))
    (OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(gates,invalid)
    for p in policies:print(p,metrics[p]['all'])
if __name__=='__main__':main()
