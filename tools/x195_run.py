"""Five grouped folds; train small cell rankers and calibrate out of fold."""
import argparse, collections, gzip, itertools, json, pathlib, pickle, resource, time
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from .x194_run import aitqa, features, params, ranked, release, sha, body_hash, norm

ROOT=pathlib.Path(__file__).resolve().parents[1]
ARMS=('axis','source_rich','target_axis','target_rich')
LEARNT=('target_axis','target_rich')
def groups(qs,tables):
    parent={q['id']:q['id'] for q in qs}
    def root(x):
        while parent[x]!=x:x=parent[x]
        return x
    seen={}
    for q in qs:
        i=q['id']
        keys=[('table',q['table_id']),('body',body_hash(tables[q['table_id']][0])),('q',norm(q['question']))]
        if q['paraphrase_group']:keys.append(('p',q['paraphrase_group']))
        for k in keys:
            if k in seen:
                a,b=sorted((root(i),root(seen[k])));parent[b]=a
            else:seen[k]=i
    roots={i:root(i) for i in parent};fold={g:i%5 for i,g in enumerate(sorted(set(roots.values()),key=lambda g:sha(g.encode())))}
    return {i:dict(group=g,fold=fold[g]) for i,g in roots.items()}
def gold(q,it):
    ans={norm(v) for v in q['answers'] if norm(v)}
    matches=[c for c,v,*_ in it if norm(v) in ans]
    return matches[0] if len(q['answers'])==1 and len(matches)==1 else None
def calibrate(rows,golds,arm):
    opts=[]
    for p,m in itertools.product((.2,.4,.6,.8,.9),(0.,.05,.1,.2)):
        out=[release(r,arm,(p,m)) for r in rows];a=sum(v is not None for v in out);c=sum(v is not None and tuple(v)==g for v,g in zip(out,golds))
        if a>=10 and c/a>=.9:opts.append((-c,a-c,p,m,a))
    if not opts:return dict(gate=None,correct=0,accepted=0,qualified=0)
    c,w,p,m,a=min(opts);return dict(gate=[p,m],correct=-c,accepted=a,qualified=len(opts))
def main():
    p=argparse.ArgumentParser();p.add_argument('aitqa',type=pathlib.Path);p.add_argument('source',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X195-heldout-001/source-manifest.json').read_text())
    for fn,h in pin['aitqa']['hashes'].items():assert sha((a.aitqa/fn).read_bytes())==h
    rs=gzip.decompress((a.source/'receipts.json.gz').read_bytes());ps=(a.source/'params.json').read_bytes()
    assert sha(rs)==pin['source_receipt_sha256'] and sha(ps)==pin['source_parameter_sha256']
    src=json.loads(rs);source={r['id']:r for r in src['target']};qs=lambda d:[json.loads(l) for l in d.read_text().splitlines()]
    questions=qs(a.aitqa/'raw_data/aitqa_questions.jsonl');tables={t['id']:aitqa(t) for t in qs(a.aitqa/'raw_data/aitqa_tables.jsonl')};split=groups(questions,tables)
    data={};prep_s=0.;sizes={};folds=[];pars={};score_s=0.;fit_s=0.
    for q in questions:
        i=q['id'];body,it,_=tables[q['table_id']];F,_=features(q['question'],body,it);g=gold(q,it);data[i]=(it,F,g)
    prep_s=time.perf_counter()-start
    with threadpool_limits(limits=1):
        for f in range(5):
            train=[q['id'] for q in questions if split[q['id']]['fold'] not in (f,(f+1)%5) and data[q['id']][2] is not None]
            dev=[q['id'] for q in questions if split[q['id']]['fold']==(f+1)%5]
            test=[q['id'] for q in questions if split[q['id']]['fold']==f]
            assert not set(train)&(set(dev)|set(test)) and not set(dev)&set(test)
            X=[];Y=[];W=[]
            for i in train:
                it,F,g=data[i];y=np.array([int(c==g) for c,*_ in it]);assert y.sum()==1
                X.append(F);Y.extend(y);W.extend(np.where(y,1.,1/max(1,len(y)-1)))
            X=np.concatenate(X);Y=np.array(Y);W=np.array(W);models={};t0=time.perf_counter()
            for arm,k in [('target_axis',4),('target_rich',25)]:
                models[arm]=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs')).fit(X[:,:k],Y,logisticregression__sample_weight=W)
            fit_s+=time.perf_counter()-t0;pars[str(f)]={k:params(m) for k,m in models.items()};sizes[str(f)]={k:len(pickle.dumps(m,protocol=5)) for k,m in models.items()}
            def score(i):
                it,F,g=data[i];t0=time.perf_counter()
                points={'axis':F[:,0]+F[:,1]+.25*F[:,2],'source_rich':source[i]['scores']['rich_lr']}
                for arm,k in [('target_axis',4),('target_rich',25)]:points[arm]=models[arm].predict_proba(F[:,:k])[:,1] if len(F) else []
                row=dict(id=i,scores={k:[round(float(x),8) for x in v] for k,v in points.items()},ranks={k:ranked(it,v) for k,v in points.items()})
                nonlocal score_s
                score_s+=time.perf_counter()-t0
                return row
            ds=[score(i) for i in dev];ts=[score(i) for i in test]
            cal={arm:calibrate([r['ranks'] for r in ds],[data[i][2] for i in dev],arm) for arm in ('source_rich',*LEARNT)}
            for r in ts:
                r['selected']={arm:release(r['ranks'],arm,cal[arm]['gate']) for arm in cal}
                r['selected']['source_fixed']=release(r['ranks'],'source_rich',src['calibration']['rich_lr']['gate'])
            folds.append(dict(fold=f,train=train,train_candidates=len(Y),dev=ds,test=ts,calibration=cal))
            assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
    raw=json.dumps(dict(split=split,folds=folds),sort_keys=True,separators=(',',':')).encode();ps=json.dumps(pars,sort_keys=True,separators=(',',':')).encode()
    a.output.mkdir(parents=True,exist_ok=True);(a.output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0));(a.output/'params.json').write_bytes(ps)
    timing=dict(total_s=time.perf_counter()-start,prep_s=prep_s,fit_s=fit_s,score_s=score_s,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_bytes=sizes,receipt_sha256=sha(raw),model_parameter_sha256=sha(ps))
    (a.output/'timing.json').write_text(json.dumps(timing,indent=2)+'\n');print(timing)
if __name__=='__main__':main()
