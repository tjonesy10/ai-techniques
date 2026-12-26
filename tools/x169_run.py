"""Question-only arithmetic operator-sequence proposer for source expert labels."""
import argparse,collections,gzip,hashlib,json,os,pathlib,pickle,re,resource,time
os.environ['OMP_NUM_THREADS']='1';os.environ['OPENBLAS_NUM_THREADS']='1';os.environ['MKL_NUM_THREADS']='1'
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion,Pipeline
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
ROOT=pathlib.Path(__file__).resolve().parents[1];RUN=ROOT/'runs/X169-heldout-001'
PIN={'train.json':'49f237eb9779b569473b26b08048867d04635a7cc39ad6a7a5664c55bb428db6','dev.json':'a847fb7e0d61a3125a1e2909852df6b89f1ee64d2c5ff1bf689e332214deee51','test.json':'831dbfb2e785dbc227f895ce3f24046433467aec67b09db2bd6ac7692a8a30dc','LICENSE':'92c0e67bd762c15c07ba60de09558338315a8ebf99aac4f51f487179809ac087'}
THRESHOLDS=[i/100 for i in range(50,96,5)]+[.975,.99]
def sha(b):return hashlib.sha256(b).hexdigest()
def literal(s):return ' '.join(s.casefold().split())
def preprocess(s):return re.sub(r'\d+(?:[.,]\d+)*',' num ',literal(s))
def label(program):
    ops=re.findall(r'(?:^|\),\s*)([a-z_]+)\(',program)
    if not ops:raise ValueError('invalid program')
    return ','.join(ops)
def load(source):
    for f,h in PIN.items():assert sha((source/f).read_bytes())==h
    data={}
    for s,n in (('train',6251),('dev',883),('test',1147)):
        raw=json.loads((source/(s+'.json')).read_text())
        assert len(raw)==n and len({r['id'] for r in raw})==n
        data[s]=[dict(id=r['id'],group=r['filename'],text=r['qa']['question'],label=label(r['qa']['program'])) for r in raw]
    for a,b in [('train','dev'),('train','test'),('dev','test')]:assert not {r['group'] for r in data[a]}&{r['group'] for r in data[b]}
    counts=collections.Counter(r['label'] for r in data['train'])
    keep=sorted(counts,key=lambda x:(-counts[x],x))[:8]
    for rows in data.values():
        for r in rows:r['mapped']=r['label'] if r['label'] in keep else 'OTHER'
    return data,keep
def lexical(s):
    q=literal(s)
    rules={
        'subtract,divide':r'\bpercent(?:age)?\s+(?:increase|decrease|change|growth|decline|reduction)\b|\b(?:increase|decrease|change|growth|decline|reduction)\s+in\s+percent(?:age)?\b',
        'divide':r'\bpercent(?:age)?\s+of\b|\bratio\b|\bwhat portion\b|\bas a percentage of\b',
        'subtract':r'\bdifference\b|\bhow much (?:more|less)\b',
        'add':r'\bsum\b|\bcombined\b|\btotal\b',
        'add,divide':r'\baverage\b',
    }
    found=[k for k,v in rules.items() if re.search(v,q)]
    return found[0] if len(found)==1 else None
def model(arm):
    word=TfidfVectorizer(ngram_range=(1,2),max_features=12000,min_df=2,sublinear_tf=True,lowercase=False,dtype=np.float64)
    feat=word if arm=='word' else FeatureUnion([('word',word),('char',TfidfVectorizer(analyzer='char',ngram_range=(3,5),max_features=16000,min_df=2,sublinear_tf=True,lowercase=False,dtype=np.float64))])
    return Pipeline([('features',feat),('classifier',LogisticRegression(C=1,random_state=1729,max_iter=500,solver='lbfgs'))])
def gate(rows):
    other=sum(r['gold']=='OTHER' for r in rows)
    options=[]
    for t in THRESHOLDS:
        a=[r for r in rows if r['prediction']!='OTHER' and r['confidence']>=t]
        correct=sum(r['prediction']==r['gold'] for r in a);unsupported=sum(r['gold']=='OTHER' for r in a)
        if len(a)>=50 and correct/len(a)>=.9 and (other-unsupported)/other>=.9:options.append((correct,t))
    return max(options)[1] if options else None
def scores(mod,rows):
    x=[preprocess(r['text']) for r in rows]
    p=mod.predict_proba(x);classes=mod.classes_.tolist()
    out=[]
    for r,probs in zip(rows,p):
        rank=sorted(range(len(classes)),key=lambda i:(-probs[i],classes[i]));k=rank[0]
        out.append(dict(id=r['id'],gold=r['mapped'],probabilities=probs.tolist(),prediction=classes[k],confidence=float(probs[k]),top3=[classes[j] for j in rank[:3]]))
    return classes,out
def run(source):
    started=time.perf_counter();data,keep=load(source);load_s=time.perf_counter()-started
    results={};meta={}
    majority=keep[0]
    for arm in ('lexical','majority'):
        results[arm]={}
        for split in ('dev','test'):
            t=time.perf_counter();rows=[]
            for r in data[split]:
                pred=lexical(r['text']) if arm=='lexical' else majority
                rows.append(dict(id=r['id'],gold=r['mapped'],prediction=pred,accepted=pred is not None))
            results[arm][split]=rows
            meta.setdefault(arm,{})[split+'_s']=time.perf_counter()-t
    with threadpool_limits(limits=1):
        for arm in ('word','rich'):
            mod=model(arm);t=time.perf_counter()
            mod.fit([preprocess(r['text']) for r in data['train']],[r['mapped'] for r in data['train']]);fit=time.perf_counter()-t
            size=len(pickle.dumps(mod,protocol=5))
            t=time.perf_counter();classes,dev=scores(mod,data['dev']);dev_s=time.perf_counter()-t
            chosen=gate(dev);t=time.perf_counter();classes2,test=scores(mod,data['test']);test_s=time.perf_counter()-t
            assert classes==classes2
            for r in dev+test:r['accepted']=chosen is not None and r['prediction']!='OTHER' and r['confidence']>=chosen
            results[arm]=dict(classes=classes,threshold=chosen,dev=dev,test=test)
            meta[arm]=dict(fit_s=fit,model_pickle_bytes=size,dev_s=dev_s,test_s=test_s,iterations=mod.named_steps['classifier'].n_iter_.tolist())
    return dict(labels=keep,policies=results),dict(load_s=load_s,policies=meta,total_s=time.perf_counter()-started,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('--repeat',action='store_true');a=p.parse_args()
    result,meta=run(a.source)
    (RUN/('repeat.json.gz' if a.repeat else 'receipts.json.gz')).write_bytes(gzip.compress(json.dumps(result,sort_keys=True,separators=(',',':')).encode(),mtime=0))
    (RUN/('repeat-timing.json' if a.repeat else 'timing.json')).write_text(json.dumps(meta,indent=2)+'\n')
if __name__=='__main__':main()
