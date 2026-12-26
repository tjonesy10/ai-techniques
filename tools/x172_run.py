"""Page-local sparse/learned evidence retrieval, no gold modality or answer input."""
import argparse, collections, gzip, hashlib, json, math, pathlib, pickle, re, resource, time, heapq
import numpy as np
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from threadpoolctl import threadpool_limits
OUT=pathlib.Path(__file__).resolve().parents[1]/'runs/X172-heldout-001'
STOP=set('a an the of in on for to from as by with and or is are was were be been being what which how much many did does do had has have it its that this these those at during between'.split())
TOK=re.compile('[a-z0-9]+')
def toks(s):return [t for t in TOK.findall(s.lower()) if t not in STOP]
def source(x):
    c=[(f'text_{i}',str(t),'','',0) for i,t in enumerate(x['pre_text']+x['post_text'])]
    table=x['table'];heads=list(map(str,table[0])) if table else [];header=' '.join(heads[1:])
    for i,row in enumerate(table):
        row=list(map(str,row));label=row[0] if row else ''
        text=label+' | '+' | '.join((heads[j]+': ' if j<len(heads) else '')+v for j,v in enumerate(row[1:],1))
        c.append((f'table_{i}',text,label,header,1))
    return c
def bm(x):
    q=toks(x['qa']['question']);cand=source(x);ts=[toks(v[1]) for v in cand];bags=[collections.Counter(t) for t in ts]
    df=collections.Counter(k for b in bags for k in b);n=len(cand);avg=sum(map(len,ts))/max(n,1) or 1
    idf={k:math.log1p((n-df[k]+.5)/(df[k]+.5)) for k in set(q)}
    scores=[]
    for t,b in zip(ts,bags):
        z=1.5*(.25+.75*len(t)/avg)
        scores.append(sum(idf[k]*(b[k]*2.5)/(b[k]+z) for k in sorted(set(q)) if b[k]))
    return q,cand,ts,bags,idf,np.array(scores,dtype=np.float64)
def features(b):
    q,cand,ts,bags,idf,scores=b
    Q=set(q);den=max(1,len(Q));qb=set(zip(q,q[1:]));years={k for k in Q if k.isdigit() and len(k)==4 and 1900<=int(k)<=2099}
    total_idf=sum(idf[k] for k in sorted(Q)) or 1.;maxbm=float(max(scores,default=0)) or 1.
    out=[]
    for i,(c,t,b) in enumerate(zip(cand,ts,bags)):
        common=Q&b.keys();cb=set(zip(t,t[1:]));y=years&b.keys()
        label=set(toks(c[2]));header=set(toks(c[3]))
        out.append([scores[i],math.log1p(len(t)),len(common)/den,len(common)/max(1,len(b)),sum(idf[k] for k in sorted(common))/total_idf,
                    len(qb&cb)/max(1,len(qb)),len(y)/max(1,len(years)),len(Q&label)/den,len(Q&header)/den,c[4],sum(k.isdigit() for k in t),scores[i]/maxbm])
    return np.array(out,dtype=np.float64).reshape(-1,12)
def ranks(scores):return sorted(range(len(scores)),key=lambda i:(-scores[i],i))
def allocation(rows):
    # Equal aggregate number of items to fixed top5, never exceed eight.
    sizes=[min(1,len(r['learned'])) for r in rows];budget=sum(min(5,len(r['learned'])) for r in rows);heap=[]
    for i,r in enumerate(rows):
        ranked=ranks(r['learned'])
        if len(ranked)>1:heapq.heappush(heap,(-r['learned'][ranked[1]],r['id'],i,ranked))
    while sum(sizes)<budget and heap:
        _,_,i,order=heapq.heappop(heap);sizes[i]+=1
        if sizes[i]<min(8,len(order)):heapq.heappush(heap,(-rows[i]['learned'][order[sizes[i]]],rows[i]['id'],i,order))
    assert sum(sizes)==budget
    return sizes
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('--repeat',action='store_true');a=p.parse_args()
    start=time.perf_counter();manifest=json.loads((OUT/'source-manifest.json').read_text());data={}
    for split,count in [('train',6251),('dev',883),('test',1147)]:
        path=a.source/(split+'.json');raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==manifest['hashes'][path.name]
        data[split]=json.loads(raw);assert len(data[split])==count and len({x['id'] for x in data[split]})==count
    groups={s:{x['id'].rsplit('-',1)[0] for x in data[s]} for s in data}
    assert all(not(groups[a]&groups[b]) for a,b in [('train','dev'),('train','test'),('dev','test')])
    fit_start=time.perf_counter();xs=[];ys=[]
    with threadpool_limits(limits=1):
        for x in data['train']:
            b=bm(x);xs.append(features(b));gold=set(x['qa']['gold_inds']);ys.extend(int(v[0] in gold) for v in b[1])
        X=np.concatenate(xs);y=np.array(ys,dtype=np.int8);del xs,ys
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1.,random_state=2026,max_iter=300,solver='lbfgs'))
        model.fit(X,y)
        fit_s=time.perf_counter()-fit_start
        timings=dict(fit_s=fit_s,train_candidates=len(y),train_positives=int(y.sum()),model_pickle_bytes=len(pickle.dumps(model,protocol=5)),model_iterations=model[-1].n_iter_.tolist(),splits={})
        for s in ('dev','test'):
            bm_s=extra_s=predict_s=0.;records=[]
            for x in data[s]:
                t=time.perf_counter();b=bm(x);bs=np.round(b[-1],8).tolist();ranks(bs);bm_s+=time.perf_counter()-t
                t=time.perf_counter();f=features(b);extra_s+=time.perf_counter()-t
                t=time.perf_counter();probs=np.round(model.predict_proba(f)[:,1],8).tolist() if len(f) else [];ranks(probs);predict_s+=time.perf_counter()-t
                records.append(dict(id=x['id'],bm25=bs,learned=probs))
            t=time.perf_counter();sizes=allocation(records);alloc_s=time.perf_counter()-t
            for rec,k in zip(records,sizes):rec['adaptive_k']=k
            raw=json.dumps(records,separators=(',',':'),sort_keys=True).encode();name=('repeat-' if a.repeat else '')+s+'.json.gz'
            (OUT/name).write_bytes(gzip.compress(raw,mtime=0))
            timings['splits'][s]=dict(bm25_s=bm_s,additional_feature_s=extra_s,additional_learned_score_s=predict_s,allocation_s=alloc_s,uncompressed_receipt_bytes=len(raw))
    timings.update(total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (OUT/('repeat-timing.json' if a.repeat else 'timing.json')).write_text(json.dumps(timings,indent=2)+'\n')
    print({k:v for k,v in timings.items() if k!='splits'})
if __name__=='__main__':main()
