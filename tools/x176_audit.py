"""Independent rank/reference accounting, no public question-level records."""
import argparse, ast, collections, copy, gzip, hashlib, json, math, pathlib, re, zipfile
from .x172_run import toks
from . import x174_run as b
from . import x176_run as run

def coord(s):
    try:
        x=ast.literal_eval(s)
        return tuple(x) if isinstance(x,tuple) and len(x)==2 and all(type(y)==int for y in x) else None
    except (ValueError,SyntaxError,TypeError):return None

def gold(q,coords,kind):
    links=q['linked_cells']['quantity_link'].get('[ANSWER]',{}) if kind=='quantity' else q['reference_cells_map']
    raw=links.keys() if kind=='quantity' else links.values()
    if not links:return set(),'no_mapping'
    g={coord(x) for x in raw}
    if None in g or not g<=set(coords):return set(),'invalid_or_empty_mapping'
    return g,'eligible'

def tree_items(t,coords):
    table=t['texts']; maps=[]
    for field,idx in [('left_root',0),('top_root',1)]:
        paths=collections.defaultdict(list);queue=[(t[field],())]
        while queue:
            node,parent=queue.pop(0); pos=(node['row_index'],node['column_index'])
            if min(pos)>=0:
                parent=parent+(pos,); paths[pos[idx]].append(parent)
            queue.extend((child,parent) for child in node['children'])
        maps.append({k:sorted(v,key=lambda x:(-len(x),x))[0] for k,v in paths.items()})
    out=[]
    for r,c in coords:
        values=[]
        for path in (maps[0].get(r,((r,0),)),maps[1].get(c,((0,c),))):
            values.extend(str(table[i][j]) for i,j in path if j<len(table[i]))
        out.append((r,c,' | '.join(values+[str(table[r][c])])))
    return out

def bm25(question,items):
    words=set(toks(question)); docs=[toks(t) for _,_,t in items]; count=len(docs)
    freq={w:sum(w in ds for ds in docs) for w in words}; avg=sum(map(len,docs))/max(1,count) or 1
    scored=[]
    for item,doc in zip(items,docs):
        s=0.
        for word in sorted(words):
            n=doc.count(word)
            if n:s+=math.log1p((count-freq[word]+.5)/(freq[word]+.5))*2.5*n/(n+1.5*(.25+.75*len(doc)/avg))
        scored.append([item[0],item[1],round(s,8)])
    return sorted(scored,key=lambda r:(-r[2],r[0],r[1]))[:10]

def check(q,t,row):
    assert row['id']==q['id'] and set(row['ranks'])==set(run.ARMS)
    items={a:b.cells(t['texts'],a) for a in b.ARMS};coords=[i[:2] for i in items['fill']]
    items['tree']=tree_items(t,coords);assert items['tree']==run.tree_cells(t,coords)
    items['learned']=items['fill'];assert len(row['learned'])==len(coords) and all(math.isfinite(s) and 0<=s<=1 for s in row['learned'])
    for arm in run.ARMS:
        ranks=row['ranks'][arm]
        assert len(ranks)==min(10,len(coords)) and len({tuple(x[:2]) for x in ranks})==len(ranks)
        assert all(tuple(x[:2]) in set(coords) for x in ranks)
        expect=bm25(run.question_text(q['question']),items[arm]) if arm!='learned' else sorted([[i,j,s] for (i,j),s in zip(coords,row['learned'])],key=lambda x:(-x[2],x[0],x[1]))[:10]
        assert ranks==expect
    return items,coords

def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args()
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes())
    timings=[json.loads((x/'timing.json').read_text()) for x in (a.first,a.repeat)];assert timings[0]['model_sha256']==timings[1]['model_sha256']
    rows=json.loads(raw); qs=[json.loads(l) for l in (a.hitab/'test_samples_qualitycheck.jsonl').read_text().splitlines()];assert len(qs)==len(rows) and len({x['id'] for x in qs})==len(qs)
    counts=collections.Counter(); metrics=collections.defaultdict(collections.Counter);corruptions=0
    with zipfile.ZipFile(a.hitab/'tables.zip') as z:
        for q,row in zip(qs,rows):
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));items,coords=check(q,t,row)
            if not corruptions and len(coords)>=10:
                bad=[]
                for mode in range(6):
                    x=copy.deepcopy(row); arm='learned'
                    if mode==0:x['id']='wrong'
                    elif mode==1:x['ranks']['fill'][0][0]=-1
                    elif mode==2:x['ranks']['tree'][1]=x['ranks']['tree'][0]
                    elif mode==3:x['learned'][0]=2
                    elif mode==4:x['ranks'][arm][0][2]+=1
                    else:del x['ranks']['header']
                    bad.append(x)
                for x in bad:
                    try:check(q,t,x)
                    except AssertionError:corruptions+=1
                    else:raise AssertionError('corruption accepted')
            for kind in ('quantity','formula'):
                g,status=gold(q,coords,kind);counts[kind+':'+status]+=1
                if not g:continue
                for arm in run.ARMS:
                    texts={x[:2]:x[2] for x in items[arm]}
                    for k in (1,3,5,10):
                        chosen={tuple(x[:2]) for x in row['ranks'][arm][:k]}
                        for group in ('all',q['table_source'],'year' if b.YEAR.search(run.question_text(q['question'])) else 'no_year','arithmetic' if any(x not in ('none',) for x in q['aggregation']) else 'none'):
                            m=metrics[(kind,arm,k,group)]
                            m.update(dict(n=1,complete=int(g<=chosen),gold_items=len(g),retrieved_gold=len(g&chosen),items=len(chosen),selected_bytes=sum(len(texts[c].encode()) for c in chosen)))
    assert corruptions==6
    result={'all_questions':len(qs),'census':dict(counts),'corruptions_rejected':corruptions,'repeat_exact':True,'receipt_sha256':hashlib.sha256(raw).hexdigest(),'rank_lists_audited':len(qs)*len(run.ARMS),'metrics':{}}
    for (kind,arm,k,group),m in metrics.items():
        result['metrics'].setdefault(kind,{}).setdefault(f'{arm}@{k}',{})[group]={**m,'complete_rate':m['complete']/m['n'],'micro_recall':m['retrieved_gold']/m['gold_items']}
    a.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(result['census'])
    for kind in ('quantity','formula'):
        for arm in run.ARMS:print(kind,arm,result['metrics'][kind][arm+'@5']['all'])
if __name__=='__main__':main()
