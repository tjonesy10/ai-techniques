"""Frozen local temporal ambiguity routing pilot."""
import argparse, hashlib, json, re, time, resource
from pathlib import Path
import numpy as np
import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion, make_pipeline
from sklearn.linear_model import LogisticRegression

PIN = 'e71fa96f389e45d73c61915461f9b0b3f6207e956fd5b3eb72d19c66cfee9942'
THRESHOLDS = [i/100 for i in range(50,100,5)] + [.99]
def route(q):
    key = ' '.join(q.casefold().split())
    n = int(hashlib.sha256(('X248:'+key).encode()).hexdigest()[:8],16)%100
    return 'fit' if n<60 else 'cal' if n<80 else 'trial'

def stats(labels, holds):
    n = len(labels)
    a = sum(not y and not h for y,h in zip(labels,holds))
    b = sum(y and not h for y,h in zip(labels,holds))
    c = sum(not y and h for y,h in zip(labels,holds))
    d = sum(y and h for y,h in zip(labels,holds))
    return dict(total=n,correct_route=a,wrong_route=b,false_hold=c,correct_hold=d,accuracy=(a+d)/n,
                coverage=(a+b)/n,route_precision=a/(a+b) if a+b else None,ambiguity_recall=d/(b+d) if b+d else None)

def run(source,outdir):
    raw=source.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=PIN:raise ValueError('source pin')
    rows=json.loads(raw);outdir.mkdir(parents=True,exist_ok=False)
    partitions={s:[(i,x['question'],x['is_ambiguous']) for i,x in enumerate(rows) if route(x['question'])==s] for s in ('fit','cal','trial')}
    fit,cal,trial=[partitions[s] for s in ('fit','cal','trial')]
    scores={};times={};thresholds={};models={}
    for family in ('word','word_char'):
        word=TfidfVectorizer(ngram_range=(1,2),min_df=2)
        features=word if family=='word' else FeatureUnion([('word',word),('char',TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),min_df=2))])
        model=make_pipeline(features,LogisticRegression(C=1,solver='liblinear',max_iter=1000,random_state=0))
        t=time.perf_counter();c=time.process_time();model.fit([x[1] for x in fit],[x[2] for x in fit]); fitw=time.perf_counter()-t;fitc=time.process_time()-c
        modelpath=outdir/(family+'.joblib');joblib.dump(model,modelpath,compress=3)
        scores[family]={}
        for s,part in [('cal',cal),('trial',trial)]:
            t=time.perf_counter();c=time.process_time()
            values=np.round(model.predict_proba([x[1] for x in part])[:,1],12).tolist()
            times[family+'_'+s]={'wall_s':time.perf_counter()-t,'cpu_s':time.process_time()-c}
            scores[family][s]=values
        times[family+'_fit']={'wall_s':fitw,'cpu_s':fitc,'artifact_bytes':modelpath.stat().st_size}
        allowed=[]
        for threshold in THRESHOLDS:
            z=stats([x[2] for x in cal],[round(1-p,12)<threshold for p in scores[family]['cal']])
            if z['correct_route']+z['wrong_route']>=30 and z['route_precision']>=.95: allowed.append((z['coverage'],threshold))
        thresholds[family]=max(allowed)[1] if allowed else None
    majority=sum(x[2] for x in fit)*2>=len(fit)
    receipts={}
    for s,part in [('cal',cal),('trial',trial)]:
        receipts[s]=[]
        for j,(idx,q,label) in enumerate(part):
            probs={family:scores[family][s][j] for family in scores}
            policies={'majority':majority,'year':not bool(re.search(r'\b(?:1\d{3}|20\d{2})\b',q))}
            for family,p in probs.items():
                policies[family]=p>=.5
                threshold=thresholds[family]
                policies[family+'_cal']=threshold is None or round(1-p,12)<threshold
            receipts[s].append({'index':idx,'label':label,'scores':probs,'holds':policies})
    result={'counts':{s:{'rows':len(part),'ambiguous':sum(x[2] for x in part)} for s,part in partitions.items()},'thresholds':thresholds,'receipts':receipts}
    out=(outdir/'receipts.json');out.write_text(json.dumps(result,sort_keys=True,separators=(',',':')))
    return {'thresholds':thresholds,'partitions':result['counts'],'policy_stats':{s:{key:stats([r['label'] for r in rlist],[r['holds'][key] for r in rlist]) for key in rlist[0]['holds']} for s,rlist in receipts.items()},'times':times,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'receipt_sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('outdir',type=Path);a=p.parse_args();print(json.dumps(run(a.source,a.outdir),indent=2,sort_keys=True))
