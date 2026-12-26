"""Independent BM25, prefix budget and annotated evidence coverage reconstruction."""
import collections, copy, gzip, hashlib, json, math, pathlib, re, sys
OUT=pathlib.Path(__file__).resolve().parents[1]/'runs/X172-heldout-001'
STOP=set('a an the of in on for to from as by with and or is are was were be been being what which how much many did does do had has have it its that this these those at during between'.split())
def words(s):return [s for s in re.split('[^a-z0-9]+',s.lower()) if s and s not in STOP]
def candidates(x):
    entries={}
    for i,s in enumerate([*x['pre_text'],*x['post_text']]):entries['text_'+str(i)]=str(s)
    table=x['table']
    headers=[str(c) for c in table[0]] if table else []
    for i,row in enumerate(table):
        cells=[]
        for j,c in enumerate(row):
            if j==0:continue
            cells.append((headers[j]+': ' if j<len(headers) else '')+str(c))
        entries['table_'+str(i)]=(str(row[0]) if row else '')+' | '+' | '.join(cells)
    return entries
def independently_score(query,entries):
    q=sorted(set(words(query)));N=len(entries);bags=[collections.Counter(words(c)) for c in entries.values()]
    lengths=[sum(b.values()) for b in bags];avg=sum(lengths)/max(1,N) or 1
    idf={t:math.log((N+1)/(sum(t in b for b in bags)+.5)) for t in q}
    scores=[]
    for L,b in zip(lengths,bags):
        z=0.
        for term in q:
            freq=b[term]
            if freq:z+=idf[term]*2.5*freq/(freq+1.5*(.25+.75*L/avg))
        scores.append(round(z,8))
    return scores
def order(score):
    # Python stable sort over original source order.
    return sorted(range(len(score)),key=lambda k:score[k],reverse=True)
def allocation(rows):
    ranks=[order(r['learned']) for r in rows]
    # Independent equivalent globally select top marginal slots, ensuring prefix precedence
    # by the secondary index tie-break. Candidate probabilities nonincreasing by rank.
    budget=sum(min(5,len(o)) for o in ranks)
    sizes=[int(bool(o)) for o in ranks]
    offers=[]
    for i,(r,o) in enumerate(zip(rows,ranks)):
        offers.extend((-r['learned'][o[k]],r['id'],k,i) for k in range(1,min(8,len(o))))
    offers.sort()
    for _,_,k,i in offers[:budget-sum(sizes)]:
        assert k==sizes[i];sizes[i]+=1
    assert sum(sizes)==budget
    return sizes
def accumulator():return dict(n=0,complete=0,gold_items=0,retrieved_gold=0,items=0,selected_bytes=0)
def census(src,rows):
    assert len(src)==len(rows);assert len(set(x['id'] for x in src))==len(src)
    kalloc=allocation(rows);policies=[f'{a}@{k}' for a in ['bm25','learned'] for k in (1,3,5,8)]+['learned-adaptive']
    metrics={p:collections.defaultdict(accumulator) for p in policies};invalid=collections.Counter()
    for i,(x,r) in enumerate(zip(src,rows)):
        assert r['id']==x['id'] and r['adaptive_k']==kalloc[i]
        entries=candidates(x);ids=list(entries);gold=set(x['qa']['gold_inds'])
        assert len(r['bm25'])==len(r['learned'])==len(entries)
        assert all(math.isfinite(z) and z>=0 for z in r['bm25'])
        assert all(math.isfinite(z) and 0<=z<=1 for z in r['learned'])
        expected=independently_score(x['qa']['question'],entries)
        assert all(abs(a-b)<=1.1e-8 for a,b in zip(expected,r['bm25']))
        if not gold:invalid['empty_gold']+=1
        if gold-set(ids):invalid['invalid_gold_ids']+=1
        types={k.split('_')[0] for k in gold};st='table' if types=={'table'} else 'text' if types=={'text'} else 'mixed' if types=={'table','text'} else 'unknown'
        for p in policies:
            arm='bm25' if p.startswith('bm25') else 'learned';k=kalloc[i] if p=='learned-adaptive' else int(p.split('@')[1]);chosen=[ids[j] for j in order(r[arm])[:k]]
            stats=dict(n=1,complete=int(bool(gold) and gold<=set(chosen)),gold_items=len(gold),retrieved_gold=len(gold&set(chosen)),items=len(chosen),selected_bytes=sum(len(entries[j].encode()) for j in chosen))
            for label in ('all',st):
                m=metrics[p][label]
                for name,v in stats.items():m[name]+=v
    for p,by_type in metrics.items():
        for st,m in by_type.items():
            m['complete_rate']=m['complete']/m['n'];m['micro_recall']=m['retrieved_gold']/m['gold_items'] if m['gold_items'] else None
    assert metrics['learned@5']['all']['items']==metrics['learned-adaptive']['all']['items']
    return {'metrics':{p:dict(v) for p,v in metrics.items()},'invalid':dict(invalid)}
def main():
    root=pathlib.Path(sys.argv[1]);pin=json.loads((OUT/'source-manifest.json').read_text());data={}
    for s,n in [('train',6251),('dev',883),('test',1147)]:
        p=root/(s+'.json');assert hashlib.sha256(p.read_bytes()).hexdigest()==pin['hashes'][p.name];data[s]=json.loads(p.read_text());assert len(data[s])==n
    groups={s:{x['filename'] for x in data[s]} for s in data}
    assert not(groups['train']&groups['dev'] or groups['train']&groups['test'] or groups['dev']&groups['test'])
    train_cand=sum(len(candidates(x)) for x in data['train']);train_positive=sum(len(set(x['qa']['gold_inds'])&set(candidates(x))) for x in data['train'])
    timing=json.loads((OUT/'timing.json').read_text());assert timing['train_candidates']==train_cand and timing['train_positives']==train_positive
    result={};controls=[]
    for s in ('dev','test'):
        raw=gzip.decompress((OUT/(s+'.json.gz')).read_bytes());rep=gzip.decompress((OUT/('repeat-'+s+'.json.gz')).read_bytes());assert raw==rep
        rows=json.loads(raw);result[s]=census(data[s],rows)
        if s=='test':
            # Corruptions independently re-evaluated against full source census.
            for label in ('id','count','bm25','learned','allocation','repeat'):
                bad=copy.deepcopy(rows)
                if label=='id':bad[0]['id']+='fake'
                elif label=='count':bad[0]['learned'].pop()
                elif label=='bm25':bad[0]['bm25'][0]+=1
                elif label=='learned':bad[0]['learned'][0]=2.
                elif label=='allocation':bad[0]['adaptive_k']+=1
                else:bad[0]['learned'][0]=.12345678
                try:
                    if label=='repeat':assert bad==json.loads(rep)
                    else:census(data[s],bad)
                except AssertionError:controls.append(label)
    m=result['test']['metrics'];b=m['bm25@5']['all'];l=m['learned@5']['all']
    gates=dict(complete_gain=l['complete_rate']-b['complete_rate']>=.03,byte_budget=l['selected_bytes']<=1.25*b['selected_bytes'],repeat=True,corruption_controls=len(controls)==6)
    result.update(gates=gates,passed=all(gates.values()),corruptions_rejected=len(controls),report_groups={s:len(g) for s,g in groups.items()},train_candidates=train_cand,train_positives=train_positive)
    assert len(controls)==6
    (OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print('gates',gates)
    for p,st in m.items():print(p,st['all'])
if __name__=='__main__':main()
