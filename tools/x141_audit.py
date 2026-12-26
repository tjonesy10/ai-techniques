"""Independent corpus and retrieval/cluster/relevance trace verification."""
import argparse,collections,copy,hashlib,json,math,pathlib,re,resource,time
import numpy as np
from tools.x140_audit import HASHES
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def select(paths,prior):
    assert [sha(p) for p in paths]==HASHES
    assert sha(prior)==read(pathlib.Path('runs/X140-heldout-001/summary.json'))['receipt_sha256']
    data,old,older,newer=paths;excluded={i['question_id'] for i in read(old)}
    excluded.update(i['id'] for i in read(prior)['rows'])
    for p in (older,newer):
        for l in p.read_text().splitlines():
            if l:excluded.add(json.loads(l)['qid'])
    groups=collections.defaultdict(list)
    for r in read(data):
        if r['question_id'] in excluded or r['question_id'].endswith('_abs') or not r['answer_session_ids']:continue
        if r['question_type'] not in ('knowledge-update','temporal-reasoning','multi-session'):continue
        if not set(r['answer_session_ids'])<=set(r['haystack_session_ids']):continue
        groups[r['question_type']].append(r)
    cases=[];counts={}
    for t in ('knowledge-update','temporal-reasoning','multi-session'):
        g=groups[t];counts[t]=len(g);assert len(g)>=12
        cases+=sorted(g,key=lambda r:(hashlib.sha256(('X141:'+r['question_id']).encode()).hexdigest(),r['question_id']))[:12]
    return cases,counts
def verify(r,row,vec):
    ids=r['haystack_session_ids'];gold=set(r['answer_session_ids']);n=len(ids)
    assert (row['id'],row['type'],row['n'])==(r['question_id'],r['question_type'],n)
    x=vec['x'];y=vec['y'];assert x.shape==(n,384) and y.shape==(384,) and x.dtype==np.float32 and y.dtype==np.float32
    assert np.isfinite(x).all() and np.isfinite(y).all() and np.allclose(np.linalg.norm(x,axis=1),1,atol=1e-5) and np.isclose(np.linalg.norm(y),1,atol=1e-5)
    assert hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest()==row['vector_sha'] and row['vector_bytes']==x.nbytes+y.nbytes
    tok=lambda s:re.findall('[a-z0-9]+',s.lower())
    docs=[tok(' '.join(t['content'] for t in session)) for session in r['haystack_sessions']]
    q=sorted(set(tok(r['question'])));assert len(q)==row['query_terms'];f=[collections.Counter(t) for t in docs];df=collections.Counter(w for bag in f for w in bag);avg=sum(map(len,docs))/n
    def contrib(i,k):
        c=f[i][k];return math.log(1+(n-df[k]+.5)/(df[k]+.5))*2.2*c/(c+1.2*(.25+.75*len(docs[i])/avg))
    ls=[sum(contrib(i,k) for k in q) for i in range(n)];ds=(x@y).tolist()
    assert row['leaf_entries']==sum(map(len,f))
    def ranked(cand,score,count=10):
        best={}
        for i in cand:
            key=ids[i];best[key]=max(best.get(key,-math.inf),score[i])
        return sorted(best,key=lambda k:(-best[k],k))[:count],best
    results={}
    def save(m,rank,c,leaves,look,dots):
        unique={ids[i] for i in c};results[m]=dict(rank=rank[:10],candidates=sorted(unique),leaves=leaves,lookup=look,dots=dots,candidate_recall=len(unique&gold)/len(gold),metrics={str(k):dict(recall=len(set(rank[:k])&gold)/len(gold),all=int(gold<=set(rank[:k]))) for k in (5,10)})
    full=range(n);lexrank,_=ranked(full,ls,n);dense,_=ranked(full,ds,n);post=len(q)+sum(df[k] for k in q)
    save('postings',lexrank,full,n,post,0);save('dense',dense,full,0,0,n)
    # Independently compute ordinal rank fusion.
    fusion=sorted(lexrank,key=lambda k:(-(1/(61+lexrank.index(k))+1/(61+dense.index(k))),k));save('rrf',fusion,full,n,post,n)
    flat=sorted(full,key=lambda i:(-ds[i],i))[:16]
    def short(m,c,look,dots):
        rank,_=ranked(c,ls);save(m,rank,c,len(c),look+len(c)*len(q),dots)
    short('flat16',flat,0,n)
    remain=set(full);sem=[];dots=0
    while remain:
        seed=min(remain);others=sorted(remain-{seed});dots+=len(others)
        # Compute same score mathematically via matrix-vector, then separate heap-free sort.
        values=x[others]@x[seed] if others else []
        ranked_others=sorted(range(len(others)),key=lambda j:(-float(values[j]),others[j]))
        g=[seed]+[others[j] for j in ranked_others[:7]];sem.append(g);remain.difference_update(g)
    assert dots==row['cluster_dots']
    chrono=[list(range(i,min(n,i+8))) for i in range(0,n,8)]
    for name,groups in [('chrono',chrono),('semantic',sem)]:
        tr=row['trace'][name];assert groups==tr['groups']
        centers=[]
        for g in groups:
            c=np.mean(x[g],axis=0);centers.append(c/max(float(np.linalg.norm(c)),1e-12))
        vals=np.asarray(centers)@y;order=sorted(range(len(groups)),key=lambda i:(-float(vals[i]),i));assert order==tr['order']
        cand=set(i for j in order[:2] for i in groups[j]);short(name,cand,0,len(groups))
        bounds=[sum(max(contrib(i,k) for i in g) for k in q) for g in groups]
        assert np.allclose(bounds,tr['bounds'],atol=1e-10,rtol=1e-10)
        assert tr['bound_entries']==sum(len(set().union(*(f[i] for i in gr))) for gr in groups)
        explored=[];visited=[]
        for j in sorted(range(len(groups)),key=lambda i:(-bounds[i],i)):
            rank,best=ranked(explored,ls)
            if len(rank)>=10 and bounds[j]<best[rank[-1]]:break
            visited.append(j);explored+=groups[j]
        assert visited==tr['visited'];rank,_=ranked(explored,ls);assert rank==lexrank[:10]
        save(name+'_bound',rank,explored,len(explored),(len(groups)+len(explored))*len(q),0)
        if name=='semantic':short('fallback',cand|set(flat[:4]),0,len(groups)+n)
    assert results==row['methods'],(row['id'],[k for k in results if results[k]!=row['methods'].get(k)])
    return results
def metrics(rows,receipt):
    out={}
    for m in rows[0]['methods']:
        a=[r['methods'][m] for r in rows]
        out[m]={k:sum(x[k] for x in a) for k in ('lookup','leaves','dots')}
        out[m]['candidate_recall']=sum(x['candidate_recall'] for x in a)/len(a);out[m]['metrics']={str(k):dict(recall=sum(x['metrics'][str(k)]['recall'] for x in a)/len(a),all=sum(x['metrics'][str(k)]['all'] for x in a)) for k in (5,10)}
    assert out==receipt['metrics']
    scan=sum(r['n']*r['query_terms'] for r in rows);assert scan==receipt['flat_scan_lookup']
    s=out['semantic'];c=out['chrono'];f=out['postings']
    gates=dict(semantic_vs_chrono=s['metrics']['5']['recall']>=c['metrics']['5']['recall']+.05,semantic_vs_flat=s['metrics']['5']['recall']>=f['metrics']['5']['recall']-.05 and s['metrics']['5']['all']>=f['metrics']['5']['all']-2,leaf_budget=s['leaves']<=out['flat16']['leaves']+2,exact_bound=all(r['methods']['semantic_bound']['rank']==r['methods']['postings']['rank'] for r in rows),bound_lookup=out['semantic_bound']['lookup']<=.75*scan)
    assert gates==receipt['gates'];return gates
def main(paths,prior,assets,out):
    t=time.perf_counter();cases,counts=select(paths,prior);r=read(out/'receipt.json');assert r['eligible']==counts and len(cases)==len(r['rows'])
    asset_manifest=read(pathlib.Path('runs/X136-heldout-001/assets.json'))
    for f in ('mini.onnx','mini-tokenizer.json'):assert sha(assets/f)==asset_manifest[f]['sha256']
    for i,(c,row) in enumerate(zip(cases,r['rows'])):
        with np.load(out/f'vectors-{i:02}.npz',allow_pickle=False) as vec:verify(c,row,vec)
    gates=metrics(r['rows'],r);controls={}
    with np.load(out/'vectors-00.npz',allow_pickle=False) as vec:
        for k in ('wrong_case','bad_vector_hash','wrong_group','wrong_bound','wrong_rank'):
            row=copy.deepcopy(r['rows'][0])
            if k=='wrong_case':row['id']='invalid'
            elif k=='bad_vector_hash':row['vector_sha']='bad'
            elif k=='wrong_group':row['trace']['semantic']['groups'][0].append(999)
            elif k=='wrong_bound':row['trace']['chrono']['bounds'][0]+=1
            else:row['methods']['semantic']['rank'].reverse()
            try:verify(cases[0],row,vec);controls[k]=False
            except AssertionError:controls[k]=True
    modified=copy.deepcopy(r);modified['metrics']['semantic']['lookup']+=1
    try:metrics(r['rows'],modified);controls['altered_aggregate']=False
    except AssertionError:controls['altered_aggregate']=True
    assert all(controls.values())
    result=dict(cases=len(cases),gates=gates,controls=controls,timing=dict(wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('data','old','older','newer','x140','assets','out'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main([a.data,a.old,a.older,a.newer],a.x140,a.assets,a.out)
