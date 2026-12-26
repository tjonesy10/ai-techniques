"""X120 catalog ranking and simulated review; no real identity merges."""
import argparse,hashlib,json,resource,time
from collections import defaultdict
from pathlib import Path
import numpy as np
try:
    from tools.entity_matching import load,lex,fields,text
    from tools.longmemeval_evidence_retrieval import Mini,sha
except ModuleNotFoundError:
    from entity_matching import load,lex,fields,text
    from longmemeval_evidence_retrieval import Mini,sha
ROOT=Path(__file__).resolve().parents[1]
ARMS=('lexical','combined','dense')
REVIEW=('hash-random','high-score','low-score','low-margin')
SCORES=(.50,.60,.70,.80,.90,.95,.975,.99)
GAPS=(0.,.01,.025,.05,.10,.20)
def hashkey(prefix,i):return hashlib.sha256((prefix+str(i)).encode()).digest()
def cohort(rows):
    entities=defaultdict(dict);ids={}
    for r in rows:
        for side in ('left','right'):
            cluster=r['cluster_id_'+side];i=r['id_'+side];f=fields(r,side)
            if i in ids:assert ids[i]==(cluster,f)
            else:ids[i]=(cluster,f)
            entities[cluster][i]=f
    assert len(entities)==500 and len(ids)==1000 and all(len(v)==2 for v in entities.values())
    cat=[];queries=[]
    for j,c in enumerate(sorted(entities,key=lambda i:(hashkey('X120:catalog:',i),i))):
        a,b=sorted(entities[c],key=lambda i:(hashkey('X120:offer:',i),i))
        if j<400:cat.append((a,c,*entities[c][a]))
        queries.append((b,c,*entities[c][b]))
    cat.sort(key=lambda z:z[0]);by_cluster={c:i for i,(_,c,_,_) in enumerate(cat)}
    truth=np.array([by_cluster.get(c,-1) for _,c,_,_ in queries])
    assert sum(truth>=0)==400
    return cat,queries,truth
def metrics(truth,idx,accepted):
    known=truth>=0;right=known&(idx==truth)&accepted;wrong=accepted&~right
    return {'correct':int(right.sum()),'wrong':int(wrong.sum()),'unresolved':int((~accepted).sum()),'unknown_wrong':int((wrong&~known).sum()),'known_wrong':int((wrong&known).sum()),'ppv':float(right.sum()/accepted.sum()) if accepted.any() else 0.}
def rank_stats(rank,truth):
    return {str(k):int(np.sum(np.any(rank[:,:k]==truth[:,None],axis=1)&(truth>=0))) for k in (1,5,20)}
def gate(scores,rank,truth):
    top=scores[np.arange(len(rank)),rank[:,0]];gap=top-scores[np.arange(len(rank)),rank[:,1]]
    records=[]
    for t in SCORES:
        for g in GAPS:
            a=(top>=t)&(gap>=g);records.append({'score':t,'margin':g,**metrics(truth,rank[:,0],a)})
    possible=[x for x in records if x['ppv']>=.98 and x['correct']>=50]
    chosen=max(possible,key=lambda x:(x['correct'],-x['wrong'],x['score'],x['margin'])) if possible else None
    return chosen,records
def evaluate(scores,rank,truth,qids,selected):
    top=scores[np.arange(len(rank)),rank[:,0]];gap=top-scores[np.arange(len(rank)),rank[:,1]]
    accepted=(top>=selected['score'])&(gap>=selected['margin']) if selected else np.zeros(len(rank),dtype=bool)
    res={'recall':rank_stats(rank,truth),'always':metrics(truth,rank[:,0],np.ones(len(rank),dtype=bool)),'gated':metrics(truth,rank[:,0],accepted),'review':{}}
    available=np.flatnonzero(~accepted).tolist()
    orderings={'hash-random':lambda i:(hashkey('X120:review:',qids[i]),qids[i]),'high-score':lambda i:(-top[i],qids[i]),'low-score':lambda i:(top[i],qids[i]),'low-margin':lambda i:(gap[i],qids[i])}
    reviews={}
    for policy in REVIEW:
        selected_idx=sorted(available,key=orderings[policy])[:100]
        found=[i for i in selected_idx if truth[i]>=0 and truth[i] in rank[i,:5]]
        exact=[i for i in selected_idx if truth[i]>=0]
        idx=rank[:,0].copy();accept=accepted.copy();idx[found]=truth[found];accept[found]=True
        res['review'][policy]={**metrics(truth,idx,accept),'requests':len(selected_idx),'helpful':len(found),'unhelpful':len(selected_idx)-len(found),'unknown_requests':len(selected_idx)-len(exact),'known_outside_top5':len(exact)-len(found),'oracle_exact_links':len(exact),'oracle_explicit_missing':len(selected_idx)-len(exact)}
        reviews[policy]={'selected':selected_idx,'found':found,'exact':exact}
    return res,reviews
def run(src,assets,out):
    started=time.perf_counter();rows=load(src);load_s=time.perf_counter()-started
    ids={s:{r['id_'+q] for r in rows[s] for q in ('left','right')} for s in ('train','valid','unseen')}
    clusters={s:{r['cluster_id_'+q] for r in rows[s] for q in ('left','right')} for s in ('train','valid','unseen')}
    assert not ids['train']&ids['valid'] and not ids['unseen']&(ids['train']|ids['valid']) and not clusters['unseen']&(clusters['train']|clusters['valid'])
    checkpoint=ROOT/'runs/X119-dev-001/summary.json';assert sha(checkpoint)=='c23e09f007a4a98a565ce60a0b43aec74170f4b2911f3c7bfca118545a1b44c1';models=json.loads(checkpoint.read_text())['models'];model=Mini(assets);out.mkdir(exist_ok=True,parents=True)
    summary={};gates={};times={}
    for split in ('valid','unseen'):
        st=time.perf_counter();cat,queries,truth=cohort(rows[split]);qids=[q[0] for q in queries];cids=[q[0] for q in cat]
        z,meta=model.encode([text(b,t) for _,_,b,t in cat+queries]);dense=z[len(cat):]@z[:len(cat)].T
        feature_start=time.perf_counter()
        lexmat=np.empty((500,400,12),dtype=np.float64)
        for i,(_,_,b,t) in enumerate(queries):
            lexmat[i]=[lex(b,t,cb,ct) for _,_,cb,ct in cat]
        feat_s=time.perf_counter()-feature_start;score_start=time.perf_counter()
        scores={'dense':dense.astype(np.float64)}
        for arm in ('lexical','combined'):
            m=models[arm];co=np.asarray(m['coef']);logits=lexmat@co[:12]+m['intercept']
            if arm=='combined':logits+=dense*co[12]
            scores[arm]=1/(1+np.exp(-logits))
        ranks={arm:np.argsort(-score,axis=1,kind='stable') for arm,score in scores.items()}
        score_s=time.perf_counter()-score_start
        for arm in ARMS:
            if split=='valid':chosen,grid=gate(scores[arm],ranks[arm],truth);gates[arm]={'chosen':chosen,'grid':grid}
            m,rr=evaluate(scores[arm],ranks[arm],truth,qids,gates[arm]['chosen'])
            summary[split+'|'+arm]=m
            (out/(split+'-'+arm+'-review.json')).write_text(json.dumps(rr,separators=(',',':'))+'\n')
        np.savez_compressed(out/(split+'.npz'),cat_ids=np.array(cids),query_ids=np.array(qids),truth=truth,vectors=z,lex=lexmat,dense=dense,**{a+'_scores':scores[a] for a in ARMS},**{a+'_rank':ranks[a] for a in ARMS})
        times[split]={'encode':meta,'feature_s':feat_s,'score_rank_s':score_s,'whole_s':time.perf_counter()-st,'lex_bytes':lexmat.nbytes,'vector_bytes':z.nbytes}
        print(split,'elapsed',round(time.perf_counter()-started,2),flush=True)
    (out/'summary.json').write_text(json.dumps({'summary':summary,'gates':gates,'coefficient_source_sha':sha(checkpoint)},indent=2)+'\n')
    (out/'timing.json').write_text(json.dumps({'load_s':load_s,'setup_s':model.s,'times':times,'elapsed_s':time.perf_counter()-started,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('assets',type=Path);p.add_argument('out',type=Path);a=p.parse_args();run(a.source,a.assets,a.out)
