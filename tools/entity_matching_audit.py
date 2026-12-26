"""Separate X119 feature, probability, calibration and split audit."""
import argparse,copy,gzip,hashlib,json,re,time,unicodedata,zipfile
from collections import Counter
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
SOURCE='57fca0c66bd1d7a09298dfb5df4ed6428251487517e9cfbce209aad99388359d'
MEMBERS=['000un_train_small','000un_valid_small','000un_gs','050un_gs','100un_gs']
SPLITS=['train','valid','seen','half','unseen']
FEATURES={'lexical':list(range(12)),'dense':[12],'combined':list(range(13))}
def source_rows(p):
    assert hashlib.file_digest(p.open('rb'),'sha256').hexdigest()==SOURCE
    with zipfile.ZipFile(p) as z:
        return {s:[json.loads(x) for x in gzip.GzipFile(fileobj=z.open('wdcproducts50cc50rnd'+m+'.json.gz'))] for s,m in zip(SPLITS,MEMBERS,strict=True)}
def split_words(t):return re.findall(r'[a-z0-9]+',unicodedata.normalize('NFKC',t).casefold())
def f(r):
    def get(side):
        brand=split_words(r['brand_'+side] or '');title=split_words(r['title_'+side] or '')
        w=set(brand+title);txt=' '.join(brand+title)
        cod={x for x in w if any('a'<=c<='z' for c in x) and any('0'<=c<='9' for c in x)}
        n={x for x in w if x.isdecimal()}
        tri={''.join(z) for z in zip(txt,txt[1:],txt[2:])}
        return brand,title,w,txt,cod,n,tri
    l1,t1,a,x,c1,d1,h1=get('left');l2,t2,b,y,c2,d2,h2=get('right')
    def jac(a,b):return len(a.intersection(b))/max(1,len(a.union(b)))
    return np.array([jac(a,b),jac(h1,h2),int(bool(t1) and t1==t2),int(bool(l1) and l1==l2),int(bool(l1 and l2)),jac(c1,c2),int(bool(c1 and c2)),int(bool(c1.intersection(c2))),int(bool(c1 and c2 and c1.isdisjoint(c2))),min(len(x),len(y))/max(1,len(x),len(y)),len(a.intersection(b))/max(1,min(len(a),len(b))),jac(d1,d2)])
def metric(y,p):
    c=Counter((int(a),bool(b)) for a,b in zip(y,p,strict=True));tp=c[1,True];fp=c[0,True];fn=c[1,False];tn=c[0,False]
    return {'tp':tp,'fp':fp,'fn':fn,'tn':tn,'f1':2*tp/max(1,2*tp+fp+fn),'ppv':tp/max(1,tp+fp),'recall':tp/max(1,tp+fn)}
def check(r,source,vector):
    assert (r['pair_id'],r['label'],r['hard'])==(source['pair_id'],source['label'],source['is_hard_negative'])
    expected=np.r_[f(source),float(np.dot(vector[source['id_left']],vector[source['id_right']]))]
    assert np.allclose(expected,r['features'],atol=1e-9,rtol=0.)
    return expected
def score(x,features,m):
    assert m['features']==features
    x=x[:,features];z=x@np.array(m['coef'])+m['intercept']
    return 1/(1+np.exp(-z))
def audit(src,out,diagnostic=False):
    st=time.perf_counter();rows=source_rows(src);models=json.loads((out/'models.json').read_text());summary=json.loads((out/'summary.json').read_text())
    saved=np.load(out/'vectors.npz');assert len(set(saved['ids']))==len(saved['ids'])
    vec=dict(zip(saved['ids'],saved['vectors'],strict=True));assert np.allclose(np.linalg.norm(saved['vectors'],axis=1),1.,atol=1e-5)
    ids={};clusters={};allpairs={};x={};y={};probs={};hard={};feature_count=0
    for s in SPLITS:
        srcrows=rows[s];recs=[json.loads(l) for l in (out/(s+'.jsonl')).open()]
        assert len(srcrows)==len(recs);assert len({r['pair_id'] for r in srcrows})==len(srcrows)
        ids[s]={r['id_'+q] for r in srcrows for q in ('left','right')}
        clusters[s]={r['cluster_id_'+q] for r in srcrows for q in ('left','right')}
        allpairs[s]={r['pair_id'] for r in srcrows}
        x[s]=np.stack([check(r,z,vec) for r,z in zip(recs,srcrows,strict=True)])
        y[s]=np.asarray([z['label'] for z in srcrows]);hard[s]=np.asarray([z['is_hard_negative'] for z in srcrows]);feature_count+=x[s].size
        probs[s]={}
        for arm,features in FEATURES.items():
            p=score(x[s],features,models[arm]);assert np.allclose(p,[r['prob'][arm] for r in recs],atol=1e-12,rtol=0.)
            probs[s][arm]=p
        print('audited',s,flush=True)
    assert set(vec)==set.union(*ids.values())
    assert not ids['train']&ids['valid']
    contamination={s:{'train_offer_overlap':len(ids[s]&ids['train']),'valid_offer_overlap':len(ids[s]&ids['valid']),'train_pair_overlap':len(allpairs[s]&allpairs['train']),'valid_pair_overlap':len(allpairs[s]&allpairs['valid']),'affected_rows':sum(bool({r['id_left'],r['id_right']}&(ids['train']|ids['valid'])) for r in rows[s])} for s in ('seen','half','unseen')}
    if not diagnostic:assert all(v['affected_rows']==0 for v in contamination.values()),contamination
    assert contamination['unseen']['affected_rows']==0
    assert not clusters['unseen']&(clusters['train']|clusters['valid'])
    overlaps={s:{'offers':len(ids[s]),'clusters':len(clusters[s]),'seen_train_clusters':len(clusters[s]&clusters['train']),'seen_valid_clusters':len(clusters[s]&clusters['valid'])} for s in SPLITS}
    r=json.loads((out/'train.jsonl').open().readline());orig=rows['train'][0]
    def bad(m):
        q=copy.deepcopy(r);m(q)
        try:check(q,orig,vec)
        except AssertionError:return True
        return False
    controls={'pair':bad(lambda q:q.update(pair_id='wrong')),'label':bad(lambda q:q.update(label=1-q['label'])),'hard':bad(lambda q:q.update(hard=not q['hard'])),'lexical':bad(lambda q:q['features'].__setitem__(0,-1.)),'cosine':bad(lambda q:q['features'].__setitem__(12,-2.))}
    # Deliberately corrupt learned probabilities; independent sigmoid must detect.
    controls['probability']=not np.allclose([r['prob']['combined']+.05],score(x['train'][:1],FEATURES['combined'],models['combined']),atol=1e-12,rtol=0.)
    assert all(controls.values())
    strata={};thresholds={}
    for arm,features in FEATURES.items():
        m=models[arm]
        refit=LogisticRegression(C=1.,random_state=20261226,class_weight='balanced',max_iter=1000).fit(x['train'][:,features],y['train'])
        assert np.allclose(refit.coef_[0],m['coef'],atol=1e-8,rtol=0.) and abs(refit.intercept_[0]-m['intercept'])<1e-8
        p=probs['valid'][arm]
        grid=[{'t':i/20,**metric(y['valid'],p>=i/20)} for i in range(1,20)]
        grid2=[{'t':t,**metric(y['valid'],p>=t)} for t in [i/20 for i in range(10,20)]+[.975,.99]]
        t=sorted(grid,key=lambda q:(-q['f1'],-q['t']))[0]['t']
        possible=[q for q in grid2 if q['ppv']>=.98 and q['tp']>=50]
        g=sorted(possible,key=lambda q:(-q['tp'],-q['t']))[0]['t'] if possible else None
        assert (m['threshold'],m['gate'],m['grid'],m['gate_grid'])==(t,g,grid,grid2)
        thresholds[arm]={'f1':t,'gate':g}
        for s in SPLITS:
            p=probs[s][arm];standard=p>=t;gate=p>=g if g is not None else np.zeros(len(p),dtype=bool)
            assert summary[s][arm]=={'f1':metric(y[s],standard),'gate':metric(y[s],gate)}
            masks={'hard':(y[s]==0)&hard[s],'random':(y[s]==0)&~hard[s]}
            strata['|'.join((s,arm))]={k:{'n':int(mask.sum()),'standard_wrong':int(np.sum(mask&standard)),'gated_wrong':int(np.sum(mask&gate))} for k,mask in masks.items()}
            if arm=='combined':
                guard=gate&(x[s][:,7]>0)&(x[s][:,8]==0)
                assert summary[s]['code_guard']==metric(y[s],guard)
                strata['|'.join((s,'code_guard'))]={k:{'n':int(mask.sum()),'gated_wrong':int(np.sum(mask&guard))} for k,mask in masks.items()}
    u=summary['unseen'];gates={'f1_gain':u['combined']['f1']['f1']>=u['lexical']['f1']['f1']+.05,'precision_and_coverage':u['combined']['gate']['ppv']>=.98 and u['combined']['gate']['tp']>=100}
    clean_diagnostic={}
    for s in ('seen','half','unseen'):
        mask=np.array([not bool({r['id_left'],r['id_right']}&(ids['train']|ids['valid'])) for r in rows[s]])
        clean_diagnostic[s]={'n':int(mask.sum()),'metrics':{arm:metric(y[s][mask],probs[s][arm][mask]>=models[arm]['threshold']) for arm in FEATURES}}
    receipt={'source_split_gate':all(v['affected_rows']==0 for v in contamination.values()),'contamination':contamination,'posthoc_clean_diagnostic':clean_diagnostic,'diagnostic_override':diagnostic,'pairs':sum(len(v) for v in rows.values()),'features':feature_count,'unique_offers':len(vec),'split_overlap':overlaps,'controls':controls,'thresholds':thresholds,'strata':strata,'gates':gates,'audit_s':time.perf_counter()-st}
    (out/'audit.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'gates':gates,'pairs':receipt['pairs'],'features':feature_count,'audit_s':receipt['audit_s']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('out',type=Path);p.add_argument('--diagnostic-overlap',action='store_true');a=p.parse_args();audit(a.source,a.out,a.diagnostic_overlap)
