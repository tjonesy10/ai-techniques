"""Independent weak label census and exact coordinate recall audit."""
import collections,copy,gzip,hashlib,json,math,pathlib,re,sys
from . import x174_audit as a
from .x172_audit import independently_score,accumulator
OUT=pathlib.Path(__file__).resolve().parents[1]/'runs/X175-heldout-001'
ARMS=('flat','header','fill','learned')
def check(table,q,r):
    assert r['id']==q['uid']
    reps={arm:a.representation(table,arm) for arm in ARMS[:3]};reps['learned']=reps['fill'];coords=list(reps['fill'])
    assert len(r['learned'])==len(coords) and all(math.isfinite(v) and 0<=v<=1 for v in r['learned'])
    for arm in ARMS:
        values=r['learned'] if arm=='learned' else independently_score(q['question'],reps[arm])
        expected=sorted([[i,j,v] for (i,j),v in zip(coords,values)],key=lambda r:(-r[2],r[0],r[1]))[:10];actual=r['ranks'][arm]
        assert len(expected)==len(actual)
        for e,b in zip(expected,actual):assert e[:2]==b[:2] and abs(e[2]-b[2])<=1.1e-8
    return reps
def main():
    root=pathlib.Path(sys.argv[1]);pin=json.loads((OUT/'source-manifest.json').read_text())
    for k,d in pin['hashes'].items():assert hashlib.sha256((root/k).read_bytes()).hexdigest()==d
    train=json.loads((root/'tatqa_tagop_train.json').read_text());dev=json.loads((root/'tatqa_tagop_dev.json').read_text());test=json.loads((root/'tatqa_dataset_test_gold.json').read_text())
    assert len(train)==2201 and len(dev)==278 and len(test)==277
    groups=[{x['table']['uid'] for x in seq} for seq in [train,dev,test]];assert all(not groups[i]&groups[j] for i,j in [(0,1),(0,2),(1,2)])
    cnt=collections.Counter()
    for x in train:
        table=x['table']['table'];coords=set(a.representation(table,'fill'))
        for q in x['questions']:
            cnt['train_questions']+=1;cnt['train_candidates']+=len(coords);pos=set()
            for v in q['mapping'].get('table',[]):
                if isinstance(v,list) and len(v)==2 and all(isinstance(i,int) for i in v) and tuple(v) in coords:pos.add(tuple(v))
                else:cnt['invalid_train_mappings']+=1
            cnt['positive_questions']+=bool(pos);cnt['train_positive_cells']+=len(pos)
    timing=json.loads((OUT/'timing.json').read_text());assert all(timing[n]==cnt.get(n,0) for n in ['train_questions','train_candidates','invalid_train_mappings','positive_questions','train_positive_cells']);assert timing['feature_dimensions']==16
    raw=gzip.decompress((OUT/'receipts.json.gz').read_bytes());repeat=gzip.decompress((OUT/'repeat.json.gz').read_bytes());assert raw==repeat
    rows=json.loads(raw);assert len(rows)==len({r['id'] for r in rows})==1663;byid={r['id']:r for r in rows}
    ps=[f'{arm}@{k}' for arm in ARMS for k in (1,3,5,10)];metrics={p:collections.defaultdict(accumulator) for p in ps};counts=collections.Counter();saved=None
    for x in test:
        table=x['table']['table']
        for q in x['questions']:
            r=byid[q['uid']];reps=check(table,q,r);gold,bad=a.gold(q,table)
            counts['all']+=1
            if bad:counts['invalid']+=1
            if not gold and not bad:counts['no_table_mapping']+=1;continue
            counts['table_mapping_questions']+=1
            if saved is None and r['learned']:saved=(table,q,r)
            strata=['all',q['answer_from'],'explicit_year' if re.search(r'(?<!\w)(19|20)\d{2}(?!\w)',q['question']) else 'no_explicit_year']
            for p in ps:
                arm,k=p.split('@');selected=[tuple(x[:2]) for x in r['ranks'][arm][:int(k)]];m=dict(n=1,complete=int(not bad and bool(gold) and gold<=set(selected)),gold_items=len(gold),retrieved_gold=len(gold&set(selected)),items=len(selected),selected_bytes=sum(len(reps[arm][ij].encode()) for ij in selected))
                for st in strata:
                    for n,v in m.items():metrics[p][st][n]+=v
    for st in metrics.values():
        for m in st.values():m['complete_rate']=m['complete']/m['n'];m['micro_recall']=m['retrieved_gold']/m['gold_items'] if m['gold_items'] else None
    table,q,r=saved;controls=[]
    for label in ('id','learned_count','learned_range','learned_rank','fill_score','repeat'):
        bad=copy.deepcopy(r)
        if label=='id':bad['id']+='fake'
        elif label=='learned_count':bad['learned'].pop()
        elif label=='learned_range':bad['learned'][0]=2
        elif label=='learned_rank':bad['ranks']['learned'][0][0]=-1
        elif label=='fill_score':bad['ranks']['fill'][0][2]+=1
        else:bad['learned'][0]=.12345678
        try:
            if label=='repeat':assert bad==r
            else:check(table,q,bad)
        except AssertionError:controls.append(label)
    assert len(controls)==6
    m=metrics['learned@5']['all'];b=metrics['fill@5']['all'];assert m['items']==b['items']
    gates=dict(gain=m['complete_rate']-b['complete_rate']>=.03,byte_budget=m['selected_bytes']<=1.25*b['selected_bytes'],repeat=True,corruption_controls=True)
    result=dict(train=dict(cnt),census=dict(counts),metrics={p:dict(v) for p,v in metrics.items()},gates=gates,passed=all(gates.values()),corruptions_rejected=len(controls))
    (OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(gates,cnt,counts)
    for p in ps:print(p,metrics[p]['all'])
if __name__=='__main__':main()
