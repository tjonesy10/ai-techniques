"""Actual frozen embedding hierarchy with source-backed BM25 comparisons."""
import argparse,collections,hashlib,json,math,pathlib,resource,time
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
from tools import x140_run as base
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def pick(paths,x140):
    data,old,older,newer=paths;assert sha(data)==base.SHA
    assert [sha(p) for p in paths[1:]]==['73b019488edb9e2407096a158e29564652b8160f6b296d886213121cc212a31c','03ede04a01db140a45ac59f3c802e2626081540bf168f728894d2cc4a2c60b4c','b193a9f4ec1f59aa591f44e321ec769f3895afe3c0b70a44488df111ba939ddc']
    assert sha(x140)==read(pathlib.Path('runs/X140-heldout-001/summary.json'))['receipt_sha256']
    exclude={r['question_id'] for r in read(old)}|{r['id'] for r in read(x140)['rows']}
    for p in (older,newer):exclude.update(json.loads(x)['qid'] for x in p.read_text().splitlines() if x)
    rows=read(data);out=[];counts={}
    for typ in base.TYPES:
        elig=[r for r in rows if r['question_type']==typ and r['question_id'] not in exclude and not r['question_id'].endswith('_abs') and r['answer_session_ids'] and set(r['answer_session_ids'])<=set(r['haystack_session_ids'])]
        elig.sort(key=lambda r:(hashlib.sha256(('X141:'+r['question_id']).encode()).hexdigest(),r['question_id']))
        counts[typ]=len(elig);assert len(elig)>=12;out.extend(elig[:12])
    return out,counts
def encoder(assets):
    manifest=read(pathlib.Path('runs/X136-heldout-001/assets.json'))
    for f in ('mini.onnx','mini-tokenizer.json'):assert sha(assets/f)==manifest[f]['sha256']
    tok=Tokenizer.from_file(str(assets/'mini-tokenizer.json'));tok.enable_padding();tok.enable_truncation(max_length=128)
    opts=ort.SessionOptions();opts.intra_op_num_threads=1;opts.inter_op_num_threads=1
    s=ort.InferenceSession(str(assets/'mini.onnx'),sess_options=opts,providers=['CPUExecutionProvider'])
    def enc(seq):
        out=[];trunc=0;tokens=0
        for i in range(0,len(seq),16):
            e=tok.encode_batch(seq[i:i+16]);trunc+=sum(bool(x.overflowing) for x in e)
            attr={'input_ids':'ids','attention_mask':'attention_mask','token_type_ids':'type_ids'}
            inputs={x.name:np.array([getattr(a,attr[x.name]) for a in e],dtype=np.int64) for x in s.get_inputs()}
            mask=inputs['attention_mask'][:,:,None].astype(np.float32);tokens+=int(mask.sum())
            h=s.run([s.get_outputs()[0].name],inputs)[0];z=(h*mask).sum(1)/mask.sum(1);z/=np.maximum(np.linalg.norm(z,axis=1,keepdims=True),1e-12);out.append(z)
        return np.concatenate(out),trunc,tokens
    return enc
def semantic_groups(x):
    remain=list(range(len(x)));groups=[];dots=0
    while remain:
        seed=remain[0];others=remain[1:];dots+=len(others)
        sims=(x[others]@x[seed]).tolist() if others else []
        chosen=[i for _,i in sorted(zip(sims,others),key=lambda y:(-y[0],y[1]))[:7]]
        group=[seed,*chosen];groups.append(group);members=set(group);remain=[i for i in remain if i not in members]
    return groups,dots
def unit(v):
    return v/max(float(np.linalg.norm(v)),1e-12)
def centroid_order(groups,x,q):
    c=np.stack([unit(x[g].mean(0)) for g in groups]);scores=(c@q).tolist()
    return sorted(range(len(groups)),key=lambda i:(-scores[i],i))
def bound(groups,w,q,ids,score):
    tb=time.perf_counter();maxima=[]
    for group in groups:
        mx={}
        for i in group:
            for k,v in w[i].items():mx[k]=max(mx.get(k,0.),v)
        maxima.append(mx)
    build_s=time.perf_counter()-tb;tq=time.perf_counter()
    bounds=[sum(mx.get(k,0.) for k in q) for mx in maxima];order=sorted(range(len(groups)),key=lambda g:(-bounds[g],g))
    vals={};visited=[]
    for g in order:
        rank,best=base.rank(ids,vals)
        if len(rank)>=10 and bounds[g]<best[rank[-1]]:break
        visited.append(g);vals.update({i:score(i) for i in groups[g]})
    return vals,bounds,visited,sum(map(len,maxima)),build_s,time.perf_counter()-tq
def eval_rank(ids,gold,rank,cand,leaves,look,dots):
    g=set(gold);candids={ids[i] for i in cand}
    return dict(rank=rank,candidates=sorted(candids),leaves=leaves,lookup=look,dots=dots,candidate_recall=len(g&candids)/len(g),metrics={str(k):dict(recall=len(g&set(rank[:k]))/len(g),all=int(g<=set(rank[:k]))) for k in (5,10)})
def one(r,enc,out,index):
    ts={};t=time.perf_counter();texts,w=base.build(r);ts['lex_build_s']=time.perf_counter()-t
    ids=r['haystack_session_ids'];gold=r['answer_session_ids'];q=sorted(set(base.words(r['question'])));n=len(ids)
    t=time.perf_counter();x,dt,nt=enc([' '.join(s.split()[:96]) for s in texts]);ts['schema_encode_s']=time.perf_counter()-t
    t=time.perf_counter();y,qt,ntq=enc([r['question']]);y=y[0];ts['query_encode_s']=time.perf_counter()-t
    np.savez(out/f'vectors-{index:02}.npz',x=x,y=y)
    vector_sha=hashlib.sha256(x.tobytes()+y.tobytes()).hexdigest()
    t=time.perf_counter();post=collections.defaultdict(list)
    for i,ws in enumerate(w):
        for k,v in ws.items():post[k].append((i,v))
    ts['post_build_s']=time.perf_counter()-t
    t=time.perf_counter();ls=[0.]*n;lp=len(q)
    for k in q:
        for i,v in post.get(k,[]):ls[i]+=v;lp+=1
    lexrank,_=base.rank(ids,dict(enumerate(ls)),len(set(ids)));ts['post_query_s']=time.perf_counter()-t
    t=time.perf_counter();ds=(x@y).tolist();drank,_=base.rank(ids,dict(enumerate(ds)),len(set(ids)));ts['dense_query_s']=time.perf_counter()-t
    results={}
    def put(m,rank,cand,leaves,look,dots):results[m]=eval_rank(ids,gold,rank[:10],cand,leaves,look,dots)
    full=set(range(n));put('postings',lexrank,full,n,lp,0);put('dense',drank,full,0,0,n)
    t=time.perf_counter();lr={id:i+1 for i,id in enumerate(lexrank)};dr={id:i+1 for i,id in enumerate(drank)}
    rrf=sorted(lr,key=lambda id:(-(1/(60+lr[id])+1/(60+dr[id])),id))
    put('rrf',rrf,full,n,lp,n);ts['rrf_merge_s']=time.perf_counter()-t
    def score(i):return sum(w[i].get(k,0.) for k in q)
    def rerank(m,cand,look,dots):
        rank,_=base.rank(ids,{i:score(i) for i in sorted(cand)})
        put(m,rank,cand,len(cand),len(cand)*len(q)+look,dots)
    t=time.perf_counter();flat=sorted(range(n),key=lambda i:(-ds[i],i))[:16];rerank('flat16',set(flat),0,n);ts['flat16_rerank_s']=time.perf_counter()-t
    t=time.perf_counter();chrono=[list(range(i,min(i+8,n))) for i in range(0,n,8)];sem,clusterdots=semantic_groups(x);ts['semantic_cluster_s']=time.perf_counter()-t
    groups_dict=dict(chrono=chrono,semantic=sem);trace={}
    for m,groups in groups_dict.items():
        t=time.perf_counter();order=centroid_order(groups,x,y);cand={i for g in order[:2] for i in groups[g]};rerank(m,cand,0,len(groups));ts[m+'_centroid_s']=time.perf_counter()-t
        t=time.perf_counter();v,bounds,visited,size,bs,qs=bound(groups,w,q,ids,score);rank,_=base.rank(ids,v);put(m+'_bound',rank,list(v),len(v),(len(groups)+len(v))*len(q),0);ts[m+'_bound_build_s']=bs;ts[m+'_bound_query_s']=qs
        trace[m]=dict(groups=groups,order=order,bounds=bounds,visited=visited,bound_entries=size)
        assert rank==lexrank[:10]
        if m=='semantic':
            t=time.perf_counter();union=cand|set(flat[:4]);rerank('fallback',union,0,len(groups)+n);ts['fallback_rerank_s']=time.perf_counter()-t
    return dict(id=r['question_id'],type=r['question_type'],n=n,query_terms=len(q),vector_sha=vector_sha,docs_truncated=dt,query_truncated=qt,model_tokens=nt+ntq,vector_bytes=x.nbytes+y.nbytes,cluster_dots=clusterdots,leaf_entries=sum(map(len,w)),trace=trace,methods=results),ts
def summarize(rows):
    out={}
    for m in rows[0]['methods']:
        a=[r['methods'][m] for r in rows];out[m]={k:sum(x[k] for x in a) for k in ('lookup','leaves','dots')}
        out[m]['candidate_recall']=sum(x['candidate_recall'] for x in a)/len(a);out[m]['metrics']={str(k):dict(recall=sum(x['metrics'][str(k)]['recall'] for x in a)/len(a),all=sum(x['metrics'][str(k)]['all'] for x in a)) for k in (5,10)}
    s=out['semantic'];c=out['chrono'];f=out['postings'];b=out['semantic_bound'];scan=sum(r['n']*r['query_terms'] for r in rows)
    gates=dict(semantic_vs_chrono=s['metrics']['5']['recall']>=c['metrics']['5']['recall']+.05,semantic_vs_flat=s['metrics']['5']['recall']>=f['metrics']['5']['recall']-.05 and s['metrics']['5']['all']>=f['metrics']['5']['all']-2,leaf_budget=s['leaves']<=out['flat16']['leaves']+2,exact_bound=all(r['methods']['semantic_bound']['rank']==r['methods']['postings']['rank'] for r in rows),bound_lookup=b['lookup']<=.75*scan)
    return out,gates,scan
def main(paths,x140,assets,out):
    t=time.perf_counter();cases,counts=pick(paths,x140);prep=time.perf_counter()-t;tt=time.perf_counter();enc=encoder(assets);setup=time.perf_counter()-tt
    out.mkdir(exist_ok=True,parents=True);rows=[];tim=collections.Counter()
    for i,c in enumerate(cases):
        row,ts=one(c,enc,out,i);rows.append(row);tim.update(ts)
    metrics,gates,scan=summarize(rows);result=dict(rows=rows,eligible=counts,metrics=metrics,gates=gates,flat_scan_lookup=scan)
    (out/'receipt.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    tm=dict(prep_s=prep,model_setup_s=setup,components=dict(tim),wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'timing.json').write_text(json.dumps(tm,indent=2)+'\n');print(json.dumps(dict(metrics=metrics,gates=gates,timing=tm),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('data','old','older','newer','x140','assets','out'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main([a.data,a.old,a.older,a.newer],a.x140,a.assets,a.out)
