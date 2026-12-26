"""Frozen financial clarification-routing candidate; no current answer inputs."""
import argparse, hashlib, json, re, resource, time
from pathlib import Path
import numpy as np
from scipy.sparse import hstack, csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

def dump(obj): return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(',',':'))
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def years(s): return set(re.findall(r'(?<![0-9])(?:19|20)[0-9]{2}(?![0-9])',s))
def group(s): return int(sha(s),16)%5
def pacific_rows(data):
    result=[]
    for d in data:
        table=d['table']['table']
        paras=[p['text'] for p in sorted(d['paragraphs'],key=lambda p:p['order'])]
        g=sha(dump([table,paras]))
        sy=years(dump([table,paras])); hist=[]
        for turn in sorted(d['questions'],key=lambda t:t['order']):
            q=turn['question']; h=' '.join(hist[-2:]); qy,hy=years(q),years(h)
            nums=[len(sy),len(qy),len(hy),len(sy&qy),len(sy&hy),len(q.split()),len(h.split()),len(table),len(table[0]) if table else 0,len(paras),min(2,len(hist))]
            result.append(dict(id=turn['uid'],g=g,q=q,h=h,n=nums,y=int(not turn['req_clari']),rule=int(not(len(sy)>1 and not(qy|hy)))))
            a=turn['answer']; hist.append(q+' '+(a if isinstance(a,str) else dump(a)))
    return result

def abg_rows(data):
    r={}; conflicts=set()
    for d in data['data']:
        key=d['id'].rsplit('|',2); k='|'.join(key[:2])
        assert d['ambiguity'] in ('ambiguous','non_ambiguous')
        val=dict(id=k,g=key[0],q=d['target_turn']['question'],y=int(d['ambiguity']=='non_ambiguous'))
        if k in r and r[k]!=val: conflicts.add(k)
        r[k]=val
    return [v for k,v in r.items() if k not in conflicts]

def split(rows, forbidden):
    return ([r for r in rows if r['g'] not in forbidden and group(r['g'])!=0],
            [r for r in rows if r['g'] not in forbidden and group(r['g'])==0])

def matrix(rows, fields, artifacts=None):
    parts=[]; artifact={}
    for f in fields:
        if f=='n':
            a=np.array([r[f] for r in rows],dtype=float)
            if artifacts is None:
                ss=StandardScaler().fit(a); artifact[f]={'mean':ss.mean_.tolist(),'scale':ss.scale_.tolist()}
            else: artifact[f]=artifacts[f]
            parts.append(csr_matrix((a-np.array(artifact[f]['mean']))/np.array(artifact[f]['scale'])))
        else:
            v=TfidfVectorizer(ngram_range=(1,2), min_df=2,max_features=12000,sublinear_tf=True)
            if artifacts is None:
                m=v.fit_transform([r[f] for r in rows]); artifact[f]={'vocab':{k:int(i) for k,i in v.vocabulary_.items()},'idf':v.idf_.tolist()}
            else:
                a=artifacts[f]; artifact[f]=a; v.set_params(vocabulary=a['vocab']); v.idf_=np.array(a['idf']); m=v.transform([r[f] for r in rows])
            parts.append(m)
    return hstack(parts,format='csr'),artifact

def choose(p,y):
    eligible=[(int((p>=t).sum()),float(t)) for t in np.arange(50,100)/100 if (p>=t).sum()>=50 and y[p>=t].mean()>=.95]
    return max(eligible)[1] if eligible else None

def metrics(y,pred):
    y=np.array(y); p=np.array(pred); tp=int(((y==1)&(p==1)).sum()); fp=int(((y==0)&(p==1)).sum()); tn=int(((y==0)&(p==0)).sum()); fn=int(((y==1)&(p==0)).sum())
    return dict(correct_routes=tp,incorrect_routes=fp,correct_holds=tn,incorrect_holds=fn,coverage=(tp+fp)/len(y),route_precision=tp/(tp+fp) if tp+fp else None,ambiguity_recall=tn/(tn+fp),balanced_accuracy=(tp/(tp+fn)+tn/(tn+fp))/2,accuracy=(tp+tn)/len(y),ambiguity_f1=2*tn/(2*tn+fp+fn))

def run(train, val, abg, out):
    start=time.process_time()
    tr,va,ab=pacific_rows(train),pacific_rows(val),abg_rows(abg); ft,ca=split(tr,{r['g'] for r in va}); af,ac=split(ab,set())
    y=np.array([r['y'] for r in va]); rec={r['id']:{'truth':r['y'],'group':r['g'],'pred':{'route_all':1,'year_rule':r['rule']},'scores':{}} for r in va}
    assert len(rec)==len(va)
    mods={}; results={}; timing={}
    for k,ff,a,b in [('transfer',['q'],af,ac),('question',['q'],ft,ca),('history',['q','h'],ft,ca),('source',['q','h','n'],ft,ca)]:
        s=time.process_time(); x,ar=matrix(a,ff); ly=np.array([r['y'] for r in a]); model=LogisticRegression(C=1,class_weight='balanced',solver='liblinear',max_iter=1000,random_state=0).fit(x,ly); fit=time.process_time()-s
        s=time.process_time(); cx,_=matrix(b,ff,ar); vx,_=matrix(va,ff,ar); cp=model.predict_proba(cx)[:,1]; vp=model.predict_proba(vx)[:,1]; cy=np.array([r['y'] for r in b]); t=choose(cp,cy)
        mods[k]={'fields':ff,'transforms':ar,'coef':model.coef_[0].tolist(),'intercept':model.intercept_[0], 'threshold':t}
        for r,p in zip(va,vp):
            rec[r['id']]['scores'][k]=float(p); rec[r['id']]['pred'][k]=int(p>=.5); rec[r['id']]['pred'][k+'_cal']=int(t is not None and p>=t)
        timing[k]={'fit_cpu_s':fit,'score_cpu_s':time.process_time()-s,'calibration':metrics(cy,(cp>=t).astype(int) if t is not None else np.zeros(len(cp),dtype=int))}
    for k in next(iter(rec.values()))['pred']: results[k]=metrics(y,[rec[r['id']]['pred'][k] for r in va])
    out.mkdir(parents=True,exist_ok=True)
    for n,o in [('models',mods),('receipts',rec)]: (out/(n+'.json')).write_text(dump(o))
    census={k:{'rows':len(v),'ambiguous':sum(not r['y'] for r in v),'groups':len({r['g'] for r in v})} for k,v in [('train',tr),('fit',ft),('cal',ca),('val',va),('transfer_fit',af),('transfer_cal',ac)]}
    result={'census':census,'excluded_train_rows':len(tr)-len(ft)-len(ca),'policies':results,'thresholds':{k:v['threshold'] for k,v in mods.items()},'timing':timing,'process_cpu_s':time.process_time()-start,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'model_bytes':(out/'models.json').stat().st_size,'model_sha256':sha(dump(mods)),'receipt_sha256':sha(dump(rec))}
    print(dump(result))
if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('train');p.add_argument('val');p.add_argument('abg');p.add_argument('out');a=p.parse_args()
    run(*(json.loads(Path(f).read_text()) for f in (a.train,a.val,a.abg)),Path(a.out))
