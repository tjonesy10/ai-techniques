"""Known-table lexical retrieval with explicit source paths, no labels in ranker."""
import argparse, collections, gzip, hashlib, json, math, pathlib, resource, time, unicodedata
from .x172_run import toks

ROOT=pathlib.Path(__file__).resolve().parents[1]
ARMS=('leaf','full','axis','row_context','adaptive')
KS=(1,3,5)

def norm(value):
    return ' '.join(unicodedata.normalize('NFKC',value).casefold().split())

def candidates(table):
    data=table['data'];rh=table['row_header'];ch=table['column_header']
    if rh and len(rh)!=len(data) or any(len(row)!=len(ch) for row in data):
        return None
    result=[]
    for i,row in enumerate(data):
        path=rh[i] if rh else []
        for j,value in enumerate(row):
            if not value.strip():continue
            col=ch[j];rp=' '.join(path);cp=' '.join(col)
            full=' | '.join([rp,cp,value])
            leaf=' | '.join([path[-1] if path else '',col[-1] if col else '',value])
            context=full+' | '+' | '.join(' '.join(ch[k])+': '+v for k,v in enumerate(row) if k!=j)
            result.append(((i,j),value,rp,cp,leaf,full,context))
    return result

def scores(query,docs):
    q=sorted(set(toks(query)))
    bags=[collections.Counter(toks(d)) for d in docs]
    n=len(bags);avg=sum(sum(b.values()) for b in bags)/max(n,1) or 1
    df=collections.Counter(k for b in bags for k in b)
    idf={k:math.log1p((n-df[k]+.5)/(df[k]+.5)) for k in q}
    return [sum(idf[k]*2.5*b[k]/(b[k]+1.5*(.25+.75*sum(b.values())/avg)) for k in q if b[k]) for b in bags]

def normalized(scores):
    mx=max(scores,default=0)
    return [s/mx if mx else 0. for s in scores]

def rank(query,items,arm,missing_row):
    if arm=='adaptive':arm='row_context' if missing_row else 'full'
    idx={'leaf':4,'full':5,'axis':5,'row_context':6}[arm]
    docs=[x[idx] for x in items]
    if arm=='axis':
        r,c,v=[normalized(scores(query,[x[j] for x in items])) for j in (2,3,1)]
        s=[a+b+.25*d for a,b,d in zip(r,c,v)]
    else:s=scores(query,docs)
    out=[[list(item[0]),round(score,8),len(doc.encode())] for item,score,doc in zip(items,s,docs)]
    return sorted(out,key=lambda x:(-x[1],x[0]))[:5]

def target(answers,items):
    wanted={norm(v) for v in answers if norm(v)}
    if not answers or len(wanted)==0 or any(not norm(v) for v in answers):return wanted,None,'empty-answer'
    if items is None:return wanted,None,'shape-error'
    if len(answers)!=1:return wanted,None,'multi-answer'
    coords=[x[0] for x in items if norm(x[1]) in wanted]
    if not coords:return wanted,None,'absent'
    if len(coords)>1:return wanted,None,'ambiguous'
    return wanted,coords[0],'unique'

def run(questions,tables):
    receipts=[];timing=collections.Counter()
    for q in questions:
        start=time.perf_counter();t=tables[q['table_id']];items=candidates(t);timing['shared_candidate_s']+=time.perf_counter()-start
        wanted,gold,reason=target(q['answers'],items);vals={c:norm(v) for c,v,*_ in (items or [])}
        r={'id':q['id'],'reason':reason,'candidate_count':len(items or []),'arms':{}}
        for arm in ARMS:
            start=time.perf_counter();ranked=rank(q['question'],items or [],arm,not t['row_header']);timing[arm]+=time.perf_counter()-start
            outcomes={}
            for k in KS:
                top=ranked[:k];coords=[tuple(v[0]) for v in top]
                found={vals[c] for c in coords}
                outcomes[str(k)]={'complete':bool(wanted) and all(norm(v) for v in q['answers']) and wanted<=found,'coordinate':gold is not None and gold in coords,'bytes':sum(v[2] for v in top),'slots':len(coords)}
            r['arms'][arm]={'ranked':ranked,'outcomes':outcomes}
        receipts.append(r)
    return receipts,dict(timing)

def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X193-heldout-001/source-manifest.json').read_text())
    for f,h in pin['hashes'].items():assert hashlib.sha256((a.source/f).read_bytes()).hexdigest()==h
    q=[json.loads(s) for s in (a.source/'raw_data/aitqa_questions.jsonl').read_text().splitlines()]
    ts=[json.loads(s) for s in (a.source/'raw_data/aitqa_tables.jsonl').read_text().splitlines()]
    t={x['id']:x for x in ts};assert len(t)==len(ts)==113 and len(q)==len({x['id'] for x in q})==515 and {x['table_id'] for x in q}<=set(t)
    parse=time.perf_counter()-start
    rows,times=run(q,t);raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode()
    elapsed=time.perf_counter()-start;rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    assert elapsed<240 and rss<3*1024**2
    a.output.mkdir(parents=True,exist_ok=True);(a.output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    result=dict(parse_s=parse,policy_s=times,total_s=elapsed,peak_rss_kib=rss,receipt_sha256=hashlib.sha256(raw).hexdigest(),n=len(rows))
    (a.output/'timing.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
