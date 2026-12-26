"""Independent source labels, feature reconstruction, linear scorer and gate verification."""
import argparse, collections, copy, gzip, hashlib, itertools, json, math, pathlib, re, resource, time, zipfile
from .x193_audit import bm, tokenize, n
YEAR=re.compile(r'(?<!\w)(?:19|20)\d{2}(?!\w)')
ARMS=('axis','full','axis_lr','rich_lr')
def sha(x):return hashlib.sha256(x).hexdigest()
def digest(body):return sha(json.dumps(body,sort_keys=True).encode())
def view_h(t):
    tab=t['texts'];r0=t['top_header_rows_num'];c0=t['left_header_columns_num'];maps=[]
    for name,axis in [('left_root',0),('top_root',1)]:
        paths=collections.defaultdict(list);queue=collections.deque([(t[name],())])
        while queue:
            node,parents=queue.popleft();cur=(node['row_index'],node['column_index'])
            if min(cur)>=0:
                parents=parents+(cur,);paths[cur[axis]].append(parents)
            queue.extend((ch,parents) for ch in node['children'])
        maps.append({i:sorted(seq,key=lambda p:(-len(p),p))[0] for i,seq in paths.items()})
    body=[r[c0:] for r in tab[r0:]];items={}
    for i,row in enumerate(body):
        for j,v in enumerate(row):
            if not str(v).strip():continue
            ri,ci=i+r0,j+c0
            r=maps[0].get(ri,((ri,c0-1),) if c0 else ());c=maps[1].get(ci,((r0-1,ci),) if r0 else ())
            items[i,j]=(str(v),[str(tab[x][y]) for x,y in r if y<len(tab[x])],[str(tab[x][y]) for x,y in c if y<len(tab[x])])
    return body,items,r0,c0
def view_a(t):
    body=t['data'];rh=t['row_header'];ch=t['column_header'];items={}
    if (not rh or len(rh)==len(body)) and all(len(row)==len(ch) for row in body):
        for i,row in enumerate(body):
            for j,v in enumerate(row):
                if v.strip():items[i,j]=(v,rh[i] if rh else [],ch[j])
    return body,items
def gold_h(q,view):
    body,items,r0,c0=view
    links=q['linked_cells']['quantity_link'].get('[ANSWER]',{})
    if q['aggregation']!=['none'] or len(links)!=1:return None
    m=re.fullmatch(r'\(\s*(-?\d+)\s*,\s*(-?\d+)\s*\)',next(iter(links)))
    if m is None:return None
    c=(int(m[1])-r0,int(m[2])-c0);return c if c in items else None
def evidence(v):return f"{' '.join(v[1])} | {' '.join(v[2])} | {v[0]}"
def features(question,body,items):
    if isinstance(question,list):assert len(question)==1;question=question[0]
    keys=sorted(items);docs=[[ ' '.join(items[k][1]) for k in keys],[' '.join(items[k][2]) for k in keys],[items[k][0] for k in keys],[evidence(items[k]) for k in keys],[items[k][1][-1] if items[k][1] else '' for k in keys],[items[k][2][-1] if items[k][2] else '' for k in keys]]
    raw=[bm(question,d) for d in docs];normed=[[v/max(x) if max(x,default=0) else 0 for v in x] for x in raw]
    words=tokenize(question);Q=set(words);B=set(zip(words,words[1:]));Y=set(YEAR.findall(question))
    rows={i:(items[i,j][1][-1] if items[i,j][1] else '') for i,j in keys};cols={j:(items[i,j][2][-1] if items[i,j][2] else '') for i,j in keys}
    F=[]
    for k,c in enumerate(keys):
        v,r,h=items[c];rt=tokenize(docs[0][k]);ct=tokenize(docs[1][k]);R=set(rt);C=set(ct);V=set(tokenize(v));yr=set(YEAR.findall(docs[0][k]));yc=set(YEAR.findall(docs[1][k]))
        f=[a[k] for a in normed]
        for tokens in (R,C,V,R|C):f.append(len(tokens&Q)/max(1,len(Q)))
        for tokens in (R,C,R|C):f.append(len(tokens&Q)/max(1,len(tokens|Q)))
        for t in (rt,ct):f.append(len(B&set(zip(t,t[1:])))/max(1,len(B)))
        f.extend(len(Y&y)/max(1,len(Y)) for y in (yr,yc));f.extend(int(bool(Y and y and not Y&y)) for y in (yr,yc))
        f.extend((min(8,len(r))/8,min(8,len(h))/8,int(sum(x==rows[c[0]] for x in rows.values())>1),int(sum(x==cols[c[1]] for x in cols.values())>1),c[0]/max(1,len(body)),c[1]/max(1,max(map(len,body),default=0))))
        assert len(f)==25;F.append(f)
    return keys,F,raw[3]
def logistic(f,p):
    t=p['intercept']+sum((v-m)/s*c for v,m,s,c in zip(f,p['mean'],p['scale'],p['coef'],strict=True))
    return 1/(1+math.exp(-t)) if t>=0 else math.exp(t)/(1+math.exp(t))
def confirm(q,body,items,row,params):
    assert row['id']==q['id'] and set(row['ranks'])==set(row['scores'])==set(ARMS)
    keys,F,full=features(q['question'],body,items)
    exp={'full':full,'axis':[f[0]+f[1]+.25*f[2] for f in F],'axis_lr':[logistic(f[:4],params['axis_lr']) for f in F],'rich_lr':[logistic(f,params['rich_lr']) for f in F]}
    rankings={}
    for arm in ARMS:
        obs=row['scores'][arm];expected=exp[arm];assert len(obs)==len(expected) and all(abs(x-y)<=1e-7 for x,y in zip(obs,expected))
        rankings[arm]=sorted([[list(c),v,len(evidence(items[c]).encode())] for c,v in zip(keys,obs)],key=lambda r:(-r[1],r[0]))[:5]
        assert rankings[arm]==row['ranks'][arm]
    return rankings
def gate(r,arm,threshold):
    rs=r['ranks'][arm]
    if threshold is None or len(rs)<2:return None
    return rs[0][0] if rs[0][1]>=threshold[0] and round(rs[0][1]-rs[1][1],8)>=threshold[1] else None
def calibration(rows,golds,arm):
    qualified=[]
    for score in (.2,.4,.6,.8,.9):
        for margin in (0.,.05,.1,.2):
            out=[gate(r,arm,(score,margin)) for r in rows];sel=[(g,v) for g,v in zip(golds,out) if v is not None];correct=sum(tuple(v)==g for g,v in sel)
            if len(sel)>=30 and correct/len(sel)>=.9:qualified.append((correct,len(sel),score,margin))
    if not qualified:return dict(gate=None,correct=0,accepted=0,qualified=0)
    c,a,s,m=min(qualified,key=lambda x:(-x[0],x[1]-x[0],x[2],x[3]))
    return dict(gate=[s,m],correct=c,accepted=a,qualified=len(qualified))
def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('aitqa',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes());receipt=json.loads(raw)
    ps=(a.first/'params.json').read_bytes();assert ps==(a.repeat/'params.json').read_bytes()
    times=[json.loads((d/'timing.json').read_text()) for d in (a.first,a.repeat)];assert all(t['model_parameter_sha256']==sha(ps) for t in times)
    params=json.loads(ps);assert set(params)=={'axis_lr','rich_lr'}
    for arm,d in params.items():
        k=4 if arm=='axis_lr' else 25;assert len(d['mean'])==len(d['scale'])==len(d['coef'])==k and all(x>0 for x in d['scale'])
    qs=lambda p:[json.loads(x) for x in p.read_text().splitlines()]
    train,dev=[qs(a.hitab/'data'/f'{s}_samples.jsonl') for s in ('train','dev')];target=qs(a.aitqa/'raw_data/aitqa_questions.jsonl');tt={x['id']:view_a(x) for x in qs(a.aitqa/'raw_data/aitqa_tables.jsonl')}
    assert len(train)==7417 and len(target)==515 and not({q['table_id'] for q in train}&{q['table_id'] for q in dev})
    ctr=collections.Counter();candidates=0;dset=[];golds=[];metrics=collections.defaultdict(collections.Counter);select=collections.defaultdict(collections.Counter);checks=controls=0;census=collections.Counter()
    def measure(split,rs,items,gold,answers):
        nonlocal checks
        for arm,ranks in rs.items():
            for k in (1,3,5):
                chosen=ranks[:k];keys={tuple(v[0]) for v in chosen};vals={n(items[c][0]) for c in keys}
                d=metrics[split,arm,k];d.update(n=1,eligible=int(gold is not None),correct=int(gold in keys),answer=int(bool(answers) and answers<=vals),bytes=sum(v[2] for v in chosen));checks+=1
    with zipfile.ZipFile(a.hitab/'data/tables.zip') as z:
        tables={i:view_h(json.loads(z.read('tables/raw/'+i+'.json'))) for i in {q['table_id'] for q in train+dev}}
        exclude={digest(tables[q['table_id']][0]) for q in dev}|{digest(b) for b,_ in tt.values()}
        for q in train:
            v=tables[q['table_id']]
            if digest(v[0]) in exclude:ctr['overlap']+=1;continue
            if gold_h(q,v) is None:ctr['ineligible']+=1;continue
            ctr['eligible']+=1;candidates+=len(v[1])
        assert dict(ctr)==times[0]['train_census'] and candidates==times[0]['train_candidates']
        for q in dev:
            v=tables[q['table_id']];g=gold_h(q,v)
            if g is not None:dset.append((q,v));golds.append(g)
    assert len(dset)==len(receipt['dev'])
    for (q,v),gold,row in zip(dset,golds,receipt['dev'],strict=True):
        ranks=confirm(q,*v[:2],row,params);measure('dev',ranks,v[1],gold,{n(v[1][gold][0])})
    cal={arm:calibration(receipt['dev'],golds,arm) for arm in params};assert cal==receipt['calibration']==times[0]['calibration']
    assert len(target)==len(receipt['target'])
    for q,row in zip(target,receipt['target'],strict=True):
        body,items=tt[q['table_id']];ranks=confirm(q,body,items,row,params);answers={n(v) for v in q['answers'] if n(v)}
        matches=[c for c,v in items.items() if n(v[0]) in answers];g=matches[0] if len(q['answers'])==1 and len(matches)==1 else None
        census['unique' if g is not None else 'other']+=1
        measure('target',ranks,items,g,answers)
        for arm in params:
            sel=gate(row,arm,cal[arm]['gate']);assert row['selected'][arm]==sel
            c=tuple(sel) if sel is not None else None;d=select[arm]
            d.update(n=1,eligible=int(g is not None),accepted=int(c is not None),exact=int(c is not None and c==g),answer=int(c is not None and bool(answers) and {n(items[c][0])}>=answers))
        if not controls and len(items)>2:
            for i in range(6):
                bad=copy.deepcopy(row)
                if i==0:bad['id']='wrong'
                elif i==1:bad['ranks']['axis'][0][0]=[-1,-1]
                elif i==2:bad['scores']['rich_lr'][0]+=1
                elif i==3:bad['ranks']['full'][0][2]+=1
                elif i==4:bad['selected']['rich_lr']=[-1,-1]
                else:
                    badparams=copy.deepcopy(params);badparams['rich_lr']['intercept']+=1
                    assert sha(json.dumps(badparams,sort_keys=True,separators=(',',':')).encode())!=sha(ps);controls+=1;continue
                try:
                    confirm(q,body,items,bad,params)
                    assert bad['selected']['rich_lr']==gate(bad,'rich_lr',cal['rich_lr']['gate'])
                except AssertionError:controls+=1
                else:raise AssertionError('corruption passed')
    assert controls==6 and census['unique']==440
    result={}
    for (s,arm,k),d in metrics.items():result.setdefault(s,{}).setdefault(arm,{})[str(k)]={**d,'coord_rate':d['correct']/d['eligible'],'answer_rate':d['answer']/d['n']}
    sr={}
    for arm,d in select.items():sr[arm]={**d,'precision':d['exact']/d['accepted'] if d['accepted'] else None,'coverage':d['exact']/d['eligible'],'answer_precision':d['answer']/d['accepted'] if d['accepted'] else None}
    m=result['target']['rich_lr']['1'];b=result['target']['axis']['1'];s=sr['rich_lr']
    gates=dict(gain=m['coord_rate']-b['coord_rate']>=.05,bytes=m['bytes']<=1.1*b['bytes'],precision=(s['precision'] or 0)>=.9,coverage=s['coverage']>=.2,audit=True)
    out=dict(metrics=result,selective=sr,calibration=cal,source_train_census=dict(ctr),source_train_candidates=candidates,target_census=dict(census),checks=checks,corruptions_rejected=controls,repeat_exact=True,receipt_sha256=sha(raw),model_parameter_sha256=sha(ps),audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,gates=gates,gate_pass=all(gates.values()))
    a.output.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print({arm:result['target'][arm]['1'] for arm in ARMS},sr,gates)
if __name__=='__main__':main()
