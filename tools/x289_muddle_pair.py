"""Source-disjoint, paired binary training on MuddleBench route_2."""
import argparse
from collections import defaultdict
import hashlib,json,re,time,resource
from pathlib import Path
import numpy as np
import scipy.sparse as sp
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
import joblib

SHAS={'items_public.jsonl':'f222065fb492d5f0a2b44e3e50d5f1850723b8fc172e46ffd93ab656d06f0372',
      'oracle_private.jsonl':'0f97c0e404b90ddeec21e714e51c5a0d47576d08228e2d7b24b60fdd1700ff82',
      'splits.json':'2159aee7b1d5e40fd1d8b1860003a31c63765525894c4d1a4b6e68c455a35e05'}
CELLS=('CC','AC','CI','AI')
def norm(s):return ' '.join(s.split())
def tokens(s):return re.findall(r'\w+',s.casefold())
def load(source):
    data={}
    for name,sha in SHAS.items():
        raw=(source/name).read_bytes();assert hashlib.sha256(raw).hexdigest()==sha
        data[name]=json.loads(raw) if name=='splits.json' else [json.loads(l) for l in raw.splitlines()]
    pub={r['item_id']:r for r in data['items_public.jsonl']};orc={r['item_id']:r for r in data['oracle_private.jsonl']}
    assert len(pub)==len(orc)==4352 and pub.keys()==orc.keys()
    splits={k:set(data['splits.json'][k]) for k in ('train','val','test')}
    assert all(not splits[a]&splits[b] for a,b in [('train','val'),('train','test'),('test','val')])
    assert set(data['splits.json']['heldout'])==splits['val']|splits['test']
    groups=defaultdict(dict)
    for i,r in pub.items():
        o=orc[i];c=o['cell'];q=o['quad_id'];label=int(c in ('CC','AC'))
        assert c in CELLS and o['expected_decision']['decision']==('ACT' if label else 'ASK')
        assert r['prefix_sha256']==o['prefix_sha256'] and r['shared_context_sha256']==o['shared_context_sha256']
        assert c not in groups[q]
        groups[q][c]=(i,r,label)
    result=defaultdict(list)
    for q,rs in sorted(groups.items()):
        assert set(rs)==set(CELLS)
        first=rs['CC'][1];source=first['benchmark']['name']
        assert all(r['prefix']==first['prefix'] and r['tools']==first['tools'] and r['benchmark']['name']==source for i,r,l in rs.values())
        split=[k for k,g in splits.items() if q in g];assert len(split)==1
        split=split[0]
        if source=='sgd' or (source=='hammerbench' and split=='test'):
            for c in CELLS:
                i,r,label=rs[c];t=norm(r['target_turn']['message']['content'])
                p=' '.join(x['role']+' '+norm(str(x['content'])) for x in r['prefix'] if x.get('content') is not None)
                schema=' '.join(str(x.get('name',''))+' '+str(x.get('description',''))+' '+' '.join(x.get('parameters',{}).get('required',[])) for x in r['tools'])
                result[source+'_'+split].append(dict(id=i,quad=q,cell=c,label=label,target=t,prefix=p,schema=schema))
    assert [len(result[k]) for k in ('sgd_train','sgd_val','sgd_test','hammerbench_test')]==[2088,336,628,228]
    return result

def style(row,context=False):
    t=row['target'];w=tokens(t);features=[len(t),len(w),len(set(w)),sum(c.isdigit() for c in t),t.count('?'),t.count(','),t.count('.'),t.count('!'),t.count('"'),t.count(':'),t.count("'")]
    if context:
        p=set(tokens(row['prefix']));s=set(tokens(row['schema']));a=set(w)
        features.extend([len(p),len(s),len(a&p),len(a&s),len(a&p)/max(len(a),1),len(a&s)/max(len(a),1)])
    return features

def fit_features(train,kind):
    ctx=kind=='dialogue';scaler=StandardScaler().fit([style(r,ctx) for r in train])
    vectors=[]
    if kind!='style':
        for analyzer,ngram in [('word',(1,2)),('char',(3,5))]:
            v=TfidfVectorizer(analyzer=analyzer,ngram_range=ngram,min_df=2,max_features=12000,dtype=np.float64,sublinear_tf=True)
            if ctx:v.fit([r['target'] for r in train]+[r['prefix'] for r in train])
            else:v.fit([r['target'] for r in train])
            vectors.append(v)
    return scaler,vectors,kind

def transform(rows,features):
    scaler,vs,kind=features;ctx=kind=='dialogue';parts=[sp.csr_matrix(scaler.transform([style(r,ctx) for r in rows]))]
    for v in vs:
        parts.append(v.transform([r['target'] for r in rows]))
        if ctx:parts.append(v.transform([r['prefix'] for r in rows]))
    parts.append(sp.csr_matrix(np.ones((len(rows),1))))
    return sp.hstack(parts,format='csr')

def train_model(x,rows,paired):
    y=np.array([r['label'] for r in rows]);weights=np.ones(len(rows))
    if paired:
        by={(r['quad'],r['cell']):i for i,r in enumerate(rows)}
        qs=sorted({r['quad'] for r in rows})
        good=[by[q,c] for q in qs for c in ('CC','AC')];bad=[by[q,c] for q in qs for c in ('CI','AI')]
        d=x[good]-x[bad]
        x=sp.vstack([x,d,-d],format='csr');y=np.concatenate([y,np.ones(len(good)),np.zeros(len(good))]);weights=np.concatenate([weights,np.full(2*len(good),.5)])
    model=LogisticRegression(C=1,solver='liblinear',max_iter=1000,random_state=289,fit_intercept=False)
    model.fit(x,y,sample_weight=weights)
    return model

def calibrate(rows,scores):
    y=np.array([r['label'] for r in rows]);eligible=[]
    for j in range(102):
        threshold=j/100;pred=scores>=threshold
        if np.sum(pred & (y==0))*10<=np.sum(y==0):eligible.append((int(np.sum(pred & (y==1))),threshold))
    return max(eligible)[1]

def run(source,out):
    data=load(source);out.mkdir(parents=True,exist_ok=True);train=data['sgd_train'];results={};receipts=[]
    for kind in ('style','target','dialogue'):
        start=time.process_time();wall=time.perf_counter();feat=fit_features(train,kind);x=transform(train,feat)
        fit_cpu=time.process_time()-start;fit_wall=time.perf_counter()-wall
        for paired in ((False,) if kind=='style' else (False,True)):
            name=kind+('_paired' if paired else '_ordinary');start=time.process_time();wall=time.perf_counter();m=train_model(x,train,paired);train_cpu=time.process_time()-start;train_wall=time.perf_counter()-wall
            path=out/(name+'.joblib');joblib.dump((feat,m),path,compress=3);report=dict(fit_feature_cpu_s=fit_cpu,fit_feature_wall_s=fit_wall,model_train_cpu_s=train_cpu,model_train_wall_s=train_wall,model_bytes=path.stat().st_size,features=x.shape[1],splits={})
            for split in ('sgd_val','sgd_test','hammerbench_test'):
                rows=data[split];start=time.process_time();wall=time.perf_counter();xx=transform(rows,feat);scores=m.predict_proba(xx)[:,1];cpu=time.process_time()-start;elapsed=time.perf_counter()-wall
                if split=='sgd_val':threshold=calibrate(rows,scores);report['threshold']=threshold
                report['splits'][split]=dict(cpu_s=cpu,wall_s=elapsed,rows=len(rows))
                for r,s in zip(rows,scores):receipts.append(dict(policy=name,split=split,item_id=r['id'],quad=r['quad'],cell=r['cell'],label=r['label'],score=float(s),fixed=int(s>=.5),calibrated=int(s>=threshold)))
            results[name]=report
    (out/'metrics.json').write_text(json.dumps(dict(arms=results,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),indent=2)+'\n')
    with (out/'scores.jsonl').open('w') as f:
        for r in receipts:f.write(json.dumps(r,separators=(',',':'))+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();run(a.source,a.output)
