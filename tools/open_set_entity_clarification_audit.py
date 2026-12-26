"""Independent catalog construction, features, rankings and review decisions."""
import argparse,copy,hashlib,json,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
try:
    from tools.entity_matching_audit import source_rows,f
except ModuleNotFoundError:
    from entity_matching_audit import source_rows,f
ROOT=Path(__file__).resolve().parents[1]
ARMS=('lexical','combined','dense')
POLICIES=('hash-random','high-score','low-score','low-margin')
def h(tag,key):return hashlib.sha256((tag+str(key)).encode()).hexdigest()
def construct(rows):
    by_id={};groups=defaultdict(set)
    for r in rows:
        for side in ('left','right'):
            i=r['id_'+side];c=r['cluster_id_'+side];data=(r['brand_'+side] or '',r['title_'+side] or '')
            groups[c].add(i)
            if i in by_id:assert by_id[i]==(c,data)
            by_id[i]=(c,data)
    assert len(groups)==500 and len(by_id)==1000 and all(len(v)==2 for v in groups.values())
    ordered=sorted(groups,key=lambda c:(h('X120:catalog:',c),c))
    cids=[];qids=[]
    for index,c in enumerate(ordered):
        sorted_ids=sorted(groups[c],key=lambda i:(h('X120:offer:',i),i))
        if index<400:cids.append(sorted_ids[0])
        qids.append(sorted_ids[1])
    cids.sort();lookup={by_id[i][0]:j for j,i in enumerate(cids)}
    truth=[lookup.get(by_id[i][0],-1) for i in qids]
    return cids,qids,truth,by_id
def metrics(truth,guess,mask):
    c=Counter()
    for t,g,a in zip(truth,guess,mask,strict=True):
        if not a:c['unresolved']+=1
        elif t>=0 and g==t:c['correct']+=1
        else:c['wrong']+=1;c['unknown_wrong' if t<0 else 'known_wrong']+=1
    for k in ('correct','wrong','unresolved','unknown_wrong','known_wrong'):c[k]+=0
    d=dict(c);d['ppv']=c['correct']/max(1,c['correct']+c['wrong']);return d
def verify_review(scores,ranks,truth,query_ids,gate,rr,res):
    scores=np.asarray(scores);rank=np.asarray(ranks)
    top=np.take_along_axis(scores,rank[:,:2],axis=1);margin=top[:,0]-top[:,1]
    accepted=[bool(gate and a>=gate['score'] and b>=gate['margin']) for a,b in zip(top[:,0],margin,strict=True)]
    expected={'recall':{str(k):sum(t>=0 and t in r[:k] for t,r in zip(truth,rank,strict=True)) for k in (1,5,20)},'always':metrics(truth,rank[:,0],[True]*len(truth)),'gated':metrics(truth,rank[:,0],accepted),'review':{}}
    not_accepted=[i for i,a in enumerate(accepted) if not a]
    order={'hash-random':[(h('X120:review:',q),q) for q in query_ids],'high-score':[(-s,q) for s,q in zip(top[:,0],query_ids)],'low-score':[(s,q) for s,q in zip(top[:,0],query_ids)],'low-margin':[(m,q) for m,q in zip(margin,query_ids)]}
    for pol in POLICIES:
        chosen=sorted(not_accepted,key=lambda i:order[pol][i])[:100]
        observed=[i for i in chosen if truth[i]>=0 and truth[i] in rank[i,:5]]
        exact=[i for i in chosen if truth[i]>=0]
        assert rr[pol]=={'selected':chosen,'found':observed,'exact':exact}
        g=rank[:,0].copy();a=accepted.copy()
        for i in observed:g[i]=truth[i];a[i]=True
        expected['review'][pol]={**metrics(truth,g,a),'requests':len(chosen),'helpful':len(observed),'unhelpful':len(chosen)-len(observed),'unknown_requests':len(chosen)-len(exact),'known_outside_top5':len(exact)-len(observed),'oracle_exact_links':len(exact),'oracle_explicit_missing':len(chosen)-len(exact)}
    assert expected==res
def calibrate(scores,ranks,truth,actual):
    top=np.take_along_axis(scores,ranks[:,:2],axis=1);gap=top[:,0]-top[:,1];grid=[]
    for t in (.50,.60,.70,.80,.90,.95,.975,.99):
        for g in (0.,.01,.025,.05,.10,.20):
            grid.append({'score':t,'margin':g,**metrics(truth,ranks[:,0],(top[:,0]>=t)&(gap>=g))})
    possible=[x for x in grid if x['ppv']>=.98 and x['correct']>=50]
    chosen=sorted(possible,key=lambda r:(-r['correct'],r['wrong'],-r['score'],-r['margin']))[0] if possible else None
    assert {'chosen':chosen,'grid':grid}==actual
    return chosen
def audit(src,out):
    st=time.perf_counter();rows=source_rows(src);result=json.loads((out/'summary.json').read_text())
    coeff=ROOT/'runs/X119-dev-001/summary.json';assert hashlib.file_digest(coeff.open('rb'),'sha256').hexdigest()==result['coefficient_source_sha']=='c23e09f007a4a98a565ce60a0b43aec74170f4b2911f3c7bfca118545a1b44c1'
    models=json.loads(coeff.read_text())['models']
    ids={s:{r['id_'+q] for r in rows[s] for q in ('left','right')} for s in ('train','valid','unseen')}
    clusters={s:{r['cluster_id_'+q] for r in rows[s] for q in ('left','right')} for s in ('train','valid','unseen')}
    assert not ids['train']&ids['valid'] and not ids['unseen']&(ids['train']|ids['valid']) and not clusters['unseen']&(clusters['train']|clusters['valid'])
    spans=0;verified=0;gates={};controls={}
    for split in ('valid','unseen'):
        cids,qids,truth,data=construct(rows[split]);assert len(set(cids)&set(qids))==0
        saved=np.load(out/(split+'.npz'))
        assert saved['cat_ids'].tolist()==cids and saved['query_ids'].tolist()==qids and saved['truth'].tolist()==truth
        z=saved['vectors'];assert np.allclose(np.linalg.norm(z,axis=1),1.,atol=1e-5)
        lexical=saved['lex'];dense=saved['dense'];assert lexical.shape==(500,400,12) and dense.shape==(500,400)
        # All pair features independently recomputed from the local source.
        for i,q in enumerate(qids):
            b,t=data[q][1]
            expected=np.stack([f({'brand_left':b,'title_left':t,'brand_right':data[c][1][0],'title_right':data[c][1][1]}) for c in cids])
            assert np.array_equal(expected,lexical[i]),i
            assert np.allclose(z[:400]@z[i+400],dense[i],atol=1e-6,rtol=0.)
            spans+=expected.size+len(cids)
        for arm in ARMS:
            if arm=='dense':score=dense.astype(np.float64)
            else:
                m=models[arm];co=np.asarray(m['coef']);logit=np.einsum('qcf,f->qc',lexical,co[:12])+m['intercept']
                if arm=='combined':logit+=dense*co[12]
                score=1/(1+np.exp(-logit))
            recorded=saved[arm+'_scores'];assert np.allclose(recorded,score,atol=1e-12,rtol=0.)
            rank=np.array([sorted(range(400),key=lambda j:(-p[j],cids[j])) for p in recorded])
            assert np.array_equal(rank,saved[arm+'_rank'])
            if split=='valid':gates[arm]=calibrate(recorded,rank,truth,result['gates'][arm])
            rr=json.loads((out/(split+'-'+arm+'-review.json')).read_text());res=result['summary'][split+'|'+arm]
            verify_review(recorded,rank,truth,qids,gates[arm],rr,res)
            verified+=len(qids)
            if split=='valid' and arm=='combined':
                def corrupt(label,mutator):
                    a=copy.deepcopy(rr);b=copy.deepcopy(res);mutator(a,b)
                    try:verify_review(recorded,rank,truth,qids,gates[arm],a,b)
                    except AssertionError:controls[label]=True
                    else:controls[label]=False
                corrupt('review_order',lambda r,s:r['hash-random']['selected'].reverse())
                corrupt('false_clarification',lambda r,s:r['high-score']['found'].append(1000))
                corrupt('oracle',lambda r,s:r['low-score']['exact'].append(1000))
                corrupt('wrong_links',lambda r,s:s['always'].update(wrong=-1))
                corrupt('missing_recall',lambda r,s:s['recall'].update({'5':999}))
                corrupt('budget',lambda r,s:s['review']['low-margin'].update(requests=101))
        print('audited',split,flush=True)
    assert len(controls)==6 and all(controls.values())
    s=result['summary'];u=s['unseen|combined'];gates_final={'recall_5':max(s['unseen|lexical']['recall']['5'],u['recall']['5'])>=340,'auto_gate':u['gated']['ppv']>=.98 and u['gated']['correct']>=50,'review_gain':u['review']['high-score']['correct']>=u['review']['hash-random']['correct']+10 and u['review']['high-score']['wrong']<=u['review']['hash-random']['wrong']}
    receipt={'features_and_cosines':spans,'rank_decisions':verified,'source_split_verified':True,'controls':controls,'gates':gates_final,'audit_s':time.perf_counter()-st}
    (out/'audit.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);a=p.parse_args();audit(a.source,a.out)
