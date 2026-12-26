"""BM25 candidate cells with explicit first/multi-row heading variants."""
import argparse, collections, gzip, hashlib, json, math, pathlib, re, resource, time
from .x172_run import toks
OUT=pathlib.Path(__file__).resolve().parents[1]/'runs/X174-heldout-001'
ARMS=('flat','header','fill')
YEAR=re.compile(r'(?<!\w)(?:19|20)\d{2}(?!\w)')
def use_second(table):
    return len(table)>1 and len(table[1])>0 and not str(table[1][0]).strip() and all(not re.search(r'\d',YEAR.sub('',str(v))) for v in table[1] if str(v).strip())
def header_rows(table,arm):
    if not table:return []
    raw=[list(map(str,table[0]))]
    if arm!='flat' and use_second(table):raw.append(list(map(str,table[1])))
    if arm=='fill':
        for row in raw:
            last=''
            for j,v in enumerate(row):
                if v.strip():last=v
                else:row[j]=last
    return raw
def cells(table,arm):
    headers=header_rows(table,arm);items=[]
    for i,row in enumerate(table):
        label=str(row[0]) if row else ''
        for j,value in enumerate(row):
            value=str(value)
            if not value.strip():continue
            text=' | '.join([label,*[h[j] if j<len(h) else '' for h in headers],value])
            items.append((i,j,text))
    return items
def rank(q,items):
    q=sorted(set(toks(q)));bags=[collections.Counter(toks(x[2])) for x in items]
    n=len(bags);avg=sum(sum(b.values()) for b in bags)/max(1,n) or 1
    df=collections.Counter(k for bag in bags for k in bag);idf={k:math.log1p((n-df[k]+.5)/(df[k]+.5)) for k in q}
    scored=[]
    for (i,j,_),bag in zip(items,bags):
        z=1.5*(.25+.75*sum(bag.values())/avg)
        score=sum(idf[k]*2.5*bag[k]/(bag[k]+z) for k in q if bag[k])
        scored.append([i,j,round(score,8)])
    return sorted(scored,key=lambda r:(-r[2],r[0],r[1]))[:10]
def main():
    p=argparse.ArgumentParser();p.add_argument('tatqa',type=pathlib.Path);p.add_argument('--repeat',action='store_true');a=p.parse_args()
    start=time.perf_counter();pin=json.loads((OUT/'source-manifest.json').read_text())
    for name,d in pin['hashes'].items():assert hashlib.sha256((a.tatqa/name).read_bytes()).hexdigest()==d
    data=json.loads((a.tatqa/'tatqa_dataset_test_gold.json').read_text());assert len(data)==277
    rows=[];times=dict.fromkeys(ARMS,0.)
    for x in data:
        table=x['table']['table']
        for q in x['questions']:
            ranks={}
            for arm in ARMS:
                t=time.perf_counter();items=cells(table,arm);ranks[arm]=rank(q['question'],items);times[arm]+=time.perf_counter()-t
            rows.append(dict(id=q['uid'],heading2=use_second(table),ranks=ranks))
    assert len(rows)==1663 and len({r['id'] for r in rows})==1663
    raw=json.dumps(rows,separators=(',',':'),sort_keys=True).encode()
    (OUT/(('repeat' if a.repeat else 'receipts')+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
    timing=dict(policy_seconds=times,total_seconds=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_bytes=len(raw))
    (OUT/('repeat-timing.json' if a.repeat else 'timing.json')).write_text(json.dumps(timing,indent=2)+'\n');print(timing)
if __name__=='__main__':main()
