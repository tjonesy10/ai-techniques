"""Pinned static classification only; never invoke scenario tools."""
import hashlib, json, pathlib, re, sys, time, resource
from collections import defaultdict
import numpy as np
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

ASSETS={'card.md':'8c1cfc6b9dc6111e08dbb3d6ff340ae0b2ba9926d72da10524d1278dac1b132e','splits.json':'2159aee7b1d5e40fd1d8b1860003a31c63765525894c4d1a4b6e68c455a35e05','pub.jsonl':'f222065fb492d5f0a2b44e3e50d5f1850723b8fc172e46ffd93ab656d06f0372','oracle.jsonl':'0f97c0e404b90ddeec21e714e51c5a0d47576d08228e2d7b24b60fdd1700ff82'}
def read(p):
    return list(map(json.loads,p.read_text().splitlines()))
def load(root):
    for name,digest in ASSETS.items():
        assert hashlib.sha256((root/name).read_bytes()).hexdigest()==digest
    split=json.loads((root/'splits.json').read_text())
    pub={x['item_id']:x for x in read(root/'pub.jsonl') if x['benchmark']['name']=='hammerbench'}
    oracle={x['item_id']:x for x in read(root/'oracle.jsonl') if x['item_id'] in pub}
    out={s:[] for s in ('train','val','test')}
    for s in out:
        ids=set(split[s])
        out[s]=[(pub[i],o) for i,o in sorted(oracle.items()) if o['quad_id'] in ids]
    assert [len(out[s]) for s in out]==[852,100,228]
    for a,b in [('train','val'),('train','test'),('val','test')]:
        assert not ({o['base_task_id'] for _,o in out[a]} & {o['base_task_id'] for _,o in out[b]})
    for rows in out.values():
        g=defaultdict(list)
        for p,o in rows:g[o['quad_id']].append((p,o))
        for group in g.values():
            assert {o['cell'] for _,o in group}=={'CC','AC','CI','AI'} and len(group)==4
            assert len({p['shared_context_sha256'] for p,_ in group})==1
    return out
def words(s):
    return set(re.findall(r'[a-z0-9]+',s.lower()))
def dump(x):
    return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def features(row):
    target=row['target_turn']['message']['content']
    prefix=dump(row['prefix'])
    schema=dump(row['tools'])
    a,b,c=map(words,(target,prefix,schema))
    def overlap(x,y):return len(x&y)/max(1,len(x))
    def jac(x,y):return len(x&y)/max(1,len(x|y))
    best=max(row['tools'], key=lambda t:jac(a,words(dump(t))), default={})
    param=best.get('parameters',{})
    req=param.get('required',[])
    required=' '.join(k+' '+param.get('properties',{}).get(k,{}).get('description','') for k in req)
    vals=[overlap(a,b),overlap(a,c),jac(a,words(dump(best))),len(a&words(required)),len(a),len(b),len(c)]
    return target,prefix,schema,vals
def matrices(rows, context, fitted=None):
    f=list(map(features,rows)) if context else [(r['target_turn']['message']['content'],None,None,None) for r in rows]
    cols=list(zip(*f))
    configs=[(0,'word',(1,2)),(0,'char',(3,5))]+([(1,'word',(1,2)),(2,'word',(1,2))] if context else [])
    models=[]; parts=[]
    for k,(col,an,ng) in enumerate(configs):
        vec= TfidfVectorizer(analyzer=an,ngram_range=ng,min_df=2,sublinear_tf=True,max_features=12000) if fitted is None else fitted[k]
        parts.append(vec.fit_transform(cols[col]) if fitted is None else vec.transform(cols[col]))
        models.append(vec)
    if context:
        scaler=StandardScaler() if fitted is None else fitted[-1]
        arr=np.asarray(cols[3],dtype=float)
        parts.append(csr_matrix(scaler.fit_transform(arr) if fitted is None else scaler.transform(arr)))
        models.append(scaler)
    return hstack(parts,format='csr'),models
def choose(p,y):
    rank=[]
    for t in np.arange(1,20)/20:
        ask=p>=t
        ar=float(np.mean(ask[y==1])); ac=float(np.mean(~ask[y==0]))
        rank.append(((ar>=.9,ac if ar>=.9 else ar,ar if ar>=.9 else ac,-t),float(t)))
    return max(rank)[1]
def main():
    started=time.time()
    data=load(pathlib.Path(sys.argv[1]))
    out=pathlib.Path(sys.argv[2])
    arms={}
    for name in ['target','context']:
        begin=time.perf_counter()
        x,v=matrices([p for p,_ in data['train']],name=='context')
        y=np.array([o['expected_decision']['decision']=='ASK' for _,o in data['train']])
        model=LogisticRegression(C=1,solver='liblinear',random_state=42).fit(x,y)
        fit=time.perf_counter()-begin
        begin=time.perf_counter()
        xval,_=matrices([p for p,_ in data['val']],name=='context',v)
        prob=model.predict_proba(xval)[:,1]
        threshold=choose(prob,np.array([o['expected_decision']['decision']=='ASK' for _,o in data['val']]))
        arms[name]=(v,model,fit,time.perf_counter()-begin,prob,threshold)
    # Test is unseen until all validation threshold selections are complete.
    result={'started_at_epoch':started,'assets':ASSETS,'arms':{}}
    for name,(v,model,fit,vt,val,t) in arms.items():
        start=time.perf_counter()
        x,_=matrices([p for p,_ in data['test']],name=='context',v)
        prob=model.predict_proba(x)[:,1]
        elapsed=time.perf_counter()-start
        result['arms'][name]={'fit_s':fit,'validation_s':vt,'scoring_s':elapsed,'threshold':t,
          'validation':[{'id':o['item_id'],'p':float(pr)} for (_,o),pr in zip(data['val'],val)],
          'test':[{'id':o['item_id'],'p':float(pr),'fixed':'ASK' if pr>=.5 else 'ACT','calibrated':'ASK' if pr>=t else 'ACT'} for (_,o),pr in zip(data['test'],prob)]}
    result['peak_rss_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result['completed_at_epoch']=time.time()
    assert result['peak_rss_kib']<4*1024**2
    out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
