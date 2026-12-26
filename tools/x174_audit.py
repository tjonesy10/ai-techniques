"""Independent exact coordinates, header construction, BM25 and metric audit."""
import collections,copy,gzip,hashlib,json,pathlib,re,sys
from .x172_audit import independently_score, accumulator
OUT=pathlib.Path(__file__).resolve().parents[1]/'runs/X174-heldout-001'
ARMS=('flat','header','fill')
def second(rows):
    if len(rows)<2 or not rows[1] or str(rows[1][0]).strip():return False
    return all(not re.search(r'\d',re.sub(r'(?<!\w)(19[0-9]{2}|20[0-9]{2})(?!\w)','',str(v))) for v in rows[1])
def representation(rows,arm):
    result={}
    if not rows:return result
    count=2 if arm!='flat' and second(rows) else 1
    def heading(i,j):
        row=rows[i]
        if j>=len(row):return ''
        if arm!='fill' or str(row[j]).strip():return str(row[j])
        for k in range(j-1,-1,-1):
            if str(row[k]).strip():return str(row[k])
        return ''
    for i,row in enumerate(rows):
        if not row:continue
        for j,v in enumerate(row):
            if str(v).strip():result[(i,j)]=' | '.join([str(row[0])]+[heading(k,j) for k in range(count)]+[str(v)])
    return result
def gold(q,rows):
    cells=set();invalid=False
    for m in q['mappings']:
        if 'table' not in m:continue
        v=m['table']
        if not isinstance(v,list) or len(v)!=2 or not all(isinstance(i,int) for i in v):invalid=True;continue
        i,j=v
        if not (0<=i<len(rows) and 0<=j<len(rows[i])):invalid=True;continue
        cells.add((i,j))
    return cells,invalid
def check(table,q,r):
    assert r['id']==q['uid'] and r['heading2']==second(table);reps={}
    for arm in ARMS:
        rep=representation(table,arm);scores=independently_score(q['question'],rep)
        pairs=[[*ij,v] for ij,v in zip(rep,scores)]
        rank=sorted(pairs,key=lambda r:(-r[2],r[0],r[1]))[:10]
        actual=r['ranks'][arm];assert len(rank)==len(actual)
        for a,b in zip(rank,actual):assert a[:2]==b[:2] and abs(a[2]-b[2])<=1.1e-8
        reps[arm]=rep
    return reps
def main():
    source=pathlib.Path(sys.argv[1]);pin=json.loads((OUT/'source-manifest.json').read_text())
    for n,d in pin['hashes'].items():assert hashlib.sha256((source/n).read_bytes()).hexdigest()==d
    data=json.loads((source/'tatqa_dataset_test_gold.json').read_text());raw=gzip.decompress((OUT/'receipts.json.gz').read_bytes());rep=gzip.decompress((OUT/'repeat.json.gz').read_bytes());assert raw==rep
    actual=json.loads(raw);assert len(actual)==1663
    byid={x['id']:x for x in actual};assert len(byid)==1663
    policies=[f'{arm}@{k}' for arm in ARMS for k in (1,3,5,10)];metrics={p:collections.defaultdict(accumulator) for p in policies}
    counts=collections.Counter();header_contexts=0;saved=None
    for x in data:
        table=x['table']['table'];header_contexts+=second(table)
        for q in x['questions']:
            r=byid[q['uid']];reps=check(table,q,r);cells,bad=gold(q,table)
            counts['all']+=1
            if bad:counts['invalid_table_mapping']+=1
            if not cells and not bad:counts['no_table_mapping']+=1;continue
            counts['table_mapping_questions']+=1
            if any(not str(table[i][j]).strip() for i,j in cells):counts['empty_mapped_cell']+=1
            if second(table):counts['header2_eligible_questions']+=1
            if saved is None and second(table) and all(r['ranks'][arm] for arm in ARMS):saved=(table,q,r)
            strata=['all',q['answer_from'],'explicit_year' if re.search(r'(?<!\w)(19|20)\d{2}(?!\w)',q['question']) else 'no_explicit_year','second_header' if second(table) else 'first_header_only']
            for p in policies:
                arm,k=p.split('@');selected=[tuple(x[:2]) for x in r['ranks'][arm][:int(k)]];m=dict(n=1,complete=int(not bad and bool(cells) and cells<=set(selected)),gold_items=len(cells),retrieved_gold=len(cells&set(selected)),items=len(selected),selected_bytes=sum(len(reps[arm][ij].encode()) for ij in selected))
                for st in strata:
                    for n,v in m.items():metrics[p][st][n]+=v
    for p,st in metrics.items():
        for m in st.values():
            m['complete_rate']=m['complete']/m['n'];m['micro_recall']=m['retrieved_gold']/m['gold_items'] if m['gold_items'] else None
    table,q,r=saved;controls=[]
    for label in ['id','heading2','flat_coordinate','header_score','fill_rank','repeat']:
        bad=copy.deepcopy(r)
        if label=='id':bad['id']+='fake'
        elif label=='heading2':bad['heading2']=not bad['heading2']
        elif label=='flat_coordinate':bad['ranks']['flat'][0][0]=-1
        elif label=='header_score':bad['ranks']['header'][0][2]+=1
        elif label=='fill_rank':bad['ranks']['fill'].pop()
        else:bad['ranks']['header'][0][2]+=.00001
        try:
            if label=='repeat':assert bad==r
            else:check(table,q,bad)
        except AssertionError:controls.append(label)
    assert len(controls)==6
    b=metrics['flat@5']['all'];h=metrics['header@5']['all'];assert b['items']==h['items']==metrics['fill@5']['all']['items']
    gates=dict(gain=h['complete_rate']-b['complete_rate']>=.03,byte_budget=h['selected_bytes']<=1.25*b['selected_bytes'],repeat=True,corruptions=True)
    result=dict(counts=dict(counts),header_contexts=header_contexts,metrics={k:dict(v) for k,v in metrics.items()},gates=gates,passed=all(gates.values()),corruptions_rejected=len(controls))
    (OUT/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(counts,header_contexts,gates)
    for p in policies:print(p,metrics[p]['all'])
if __name__=='__main__':main()
