"""Frozen FinQA ranker applied to author-released TAT-QA evidence locations."""
import argparse, gzip, hashlib, json, pathlib, pickle, time, resource
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
from . import x172_run as b
OUT=pathlib.Path(__file__).resolve().parents[1]/'runs/X173-heldout-001'
def sha(x):return hashlib.sha256(x).hexdigest()
def adapt(x,q):
    paras=sorted(x['paragraphs'],key=lambda p:p['order'])
    return dict(id=q['uid'],qa={'question':q['question']},pre_text=[p['text'] for p in paras],post_text=[],table=x['table']['table'])
def fusion(bs,ls):
    r1=b.ranks(bs);r2=b.ranks(ls);idx1={i:r+1 for r,i in enumerate(r1)};idx2={i:r+1 for r,i in enumerate(r2)}
    scores=[1/(60+idx1[i])+1/(60+idx2[i]) for i in range(len(bs))]
    return b.ranks(scores)
def balanced(order,ntext):
    chosen=set([i for i in order if i<ntext][:2]+[i for i in order if i>=ntext][:2])
    for i in order:
        if len(chosen)>=5:break
        chosen.add(i)
    return [i for i in order if i in chosen]
def main():
    p=argparse.ArgumentParser();p.add_argument('finqa',type=pathlib.Path);p.add_argument('tatqa',type=pathlib.Path);p.add_argument('--repeat',action='store_true');a=p.parse_args()
    start=time.perf_counter();pin=json.loads((OUT/'source-manifest.json').read_text());fp=OUT.parents[0].parent/pin['finqa_source_manifest']
    # OUT is repo/runs/X173; relative source manifest lives under repo.
    assert sha(fp.read_bytes())==pin['finqa_manifest_sha256'];finpin=json.loads(fp.read_text())
    raw=(a.finqa/'train.json').read_bytes();assert sha(raw)==finpin['hashes']['train.json'];train=json.loads(raw);assert len(train)==6251
    for f,d in pin['hashes'].items():assert sha((a.tatqa/f).read_bytes())==d
    target=json.loads((a.tatqa/'tatqa_dataset_test_gold.json').read_text());assert len(target)==277 and sum(len(x['questions']) for x in target)==1663
    fit_start=time.perf_counter();xs=[];ys=[]
    with threadpool_limits(limits=1):
        for x in train:
            z=b.bm(x);xs.append(b.features(z));gold=set(x['qa']['gold_inds']);ys.extend(int(v[0] in gold) for v in z[1])
        X=np.concatenate(xs);y=np.array(ys,dtype=np.int8);del xs,ys
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1.,random_state=2026,max_iter=300,solver='lbfgs'))
        model.fit(X,y);fit_s=time.perf_counter()-fit_start
        records=[];bm_s=feat_s=learned_s=fusion_s=0.
        for x in target:
            for q in x['questions']:
                z=adapt(x,q);t=time.perf_counter();raw=b.bm(z);bs=np.round(raw[-1],8).tolist();br=b.ranks(bs);bm_s+=time.perf_counter()-t
                t=time.perf_counter();f=b.features(raw);feat_s+=time.perf_counter()-t
                t=time.perf_counter();ls=np.round(model.predict_proba(f)[:,1],8).tolist() if len(f) else [];lr=b.ranks(ls);learned_s+=time.perf_counter()-t
                t=time.perf_counter();fr=fusion(bs,ls);balanced5=balanced(fr,len(z['pre_text']));fusion_s+=time.perf_counter()-t
                records.append(dict(id=z['id'],bm25=bs,learned=ls,bm_rank=br[:8],learned_rank=lr[:8],fusion_rank=fr[:8],balanced5=balanced5))
    assert len({r['id'] for r in records})==1663
    raw=json.dumps(records,separators=(',',':'),sort_keys=True).encode()
    name='repeat' if a.repeat else 'receipts';(OUT/(name+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
    t=dict(fit_s=fit_s,train_candidates=len(y),train_positives=int(y.sum()),model_pickle_bytes=len(pickle.dumps(model,protocol=5)),model_iterations=model[-1].n_iter_.tolist(),bm25_s=bm_s,additional_feature_s=feat_s,additional_learned_score_s=learned_s,fusion_and_balance_s=fusion_s,uncompressed_receipt_bytes=len(raw),total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (OUT/('repeat-timing.json' if a.repeat else 'timing.json')).write_text(json.dumps(t,indent=2)+'\n');print(t)
if __name__=='__main__':main()
