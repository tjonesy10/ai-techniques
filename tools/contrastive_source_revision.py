"""X125 cheap contrastive natural-language verifier, no external inference."""
import argparse,hashlib,json,re,time,resource,math
from collections import Counter,defaultdict
from difflib import SequenceMatcher
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

PINS={'dev':'544934677f5d133873e6d38f4557f8966f4efa5d3d70874ffe6913f2091b86b5','test':'7ad1808dbc30c62e0a1427a53022d0dfaff668a1fde3c4b612a2d266edd753ad'}
LABELS=('SUPPORTS','REFUTES')
THRESHOLDS=(.5,.55,.6,.65,.7,.75,.8,.85,.9,.95,.99)
NEG={'not','no','never','none','neither','without'}
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def pid(p):return h(json.dumps([p[0]['page'],p[0]['case_id'],p[0]['claim']],ensure_ascii=False,separators=(',',':')))
def rowhash(r):return h(r['unique_id']+r['evidence'])
def groups(path,split):
    blob=(path/(split+'.jsonl')).read_bytes();assert hashlib.sha256(blob).hexdigest()==PINS[split]
    g=defaultdict(lambda:defaultdict(list));counts=Counter()
    for line in blob.splitlines():
        r=json.loads(line);counts['rows']+=1
        if r['revision_type']!='real' or not r['wiki_revision_id']:counts['not_real_or_id']+=1;continue
        if r['label'] not in LABELS:counts['nonbinary']+=1;continue
        g[(r['page'],r['case_id'],r['claim'])][r['label']].append(r)
    counts['groups']=len(g);out=[]
    for v in g.values():
        if not all(k in v for k in LABELS):counts['one_label']+=1;continue
        pair=sorted([min(v[k],key=rowhash) for k in LABELS],key=rowhash)
        if pair[0]['evidence']==pair[1]['evidence']:counts['same_text']+=1;continue
        out.append(pair)
    seen=set();unique=[]
    for p in sorted(out,key=pid):
        keys={(r['claim'],r['evidence']) for r in p}
        if keys&seen:counts['duplicate_group']+=1;continue
        seen|=keys;unique.append(p)
    counts['eligible']=len(unique)
    return unique,dict(counts)
def select(path):
    dev,dc=groups(path,'dev');test,tc=groups(path,'test')
    pages={p[0]['page'] for p in dev};cases={p[0]['case_id'] for p in dev};claims={p[0]['claim'] for p in dev}
    evidence={r['evidence'] for p in dev for r in p};uids={r['unique_id'] for p in dev for r in p}
    train=[];cal=[];held=[];over=Counter()
    for p in dev:
        (cal if int(h(p[0]['page']),16)%5==0 else train).append(p)
    for p in test:
        hits=[p[0]['page'] in pages,p[0]['case_id'] in cases,p[0]['claim'] in claims,any(r['evidence'] in evidence for r in p),any(r['unique_id'] in uids for r in p)]
        for k,v in zip(('page','case','claim','evidence','unique_id'),hits):over[k]+=v
        if not any(hits):held.append(p)
    selected={'train':train[:2000],'cal':cal[:500],'test':held[:1000]}
    return selected,{'dev':dc,'test':tc,'overlaps':dict(over),'available':dict(train=len(train),cal=len(cal),test=len(held))}
def tokens(s):return re.findall(r'\b\d+(?:[.,]\d+)*\b|\b[^\W\d_]+\b',s.lower())
def ratio(a,b):return a/max(1,b)
def nums(t):return {x for x in t if x[0].isdigit()}
def features(c,e):
    a=tokens(c);b=tokens(e);A=set(a);B=set(b);N=nums(a);M=nums(b)
    C=Counter(a);E=Counter(b);ab=set(zip(a,a[1:]));eb=set(zip(b,b[1:]))
    return np.array([len(a),len(b),ratio(len(A&B),len(A)),ratio(len(A&B),len(A|B)),sum((C&E).values()),len(ab&eb),ratio(len(ab&eb),len(ab)),ratio(len(c),len(e)),len(N&M),ratio(len(N&M),len(N)),len(N^M),sum(E[x] for x in NEG),len((A&NEG)&B),SequenceMatcher(None,a[:256],b[:256],autojunk=False).ratio(),float(c.lower() in e.lower())],dtype=float)
def distinct(c,a,b):
    C=set(tokens(c));A=set(tokens(a));B=set(tokens(b));x=A-B;y=B-A;N=nums(C)
    return np.array([len(x&C)-len(y&C),ratio(len(x&C),len(x))-ratio(len(y&C),len(y)),len(x)-len(y),len(N&x)-len(N&y)],dtype=float)
def sigmoid(x):return 1/(1+np.exp(-np.clip(x,-700,700)))
def matrix(pairs):
    result=[]
    for p in pairs:
        c=p[0]['claim'];a=p[0]['evidence'];b=p[1]['evidence'];A=features(c,a);B=features(c,b)
        d=np.concatenate([A-B,distinct(c,a,b)])
        result.append((p,A,B,d,int(p[0]['label']=='SUPPORTS')))
    return result
def fit(rows):
    X=np.array([v for p,a,b,d,y in rows for v in (a,b)]);Y=np.array([v for p,a,b,d,y in rows for v in (y,1-y)])
    sc=StandardScaler().fit(X);ind=LogisticRegression(C=1,max_iter=1000,random_state=123,class_weight='balanced').fit(sc.transform(X),Y)
    D=np.array([v for p,a,b,d,y in rows for v in (d,-d)]);Z=Y
    rms=np.sqrt(np.mean(D*D,axis=0));rms[rms==0]=1
    pair=LogisticRegression(C=1,max_iter=1000,random_state=123,fit_intercept=False).fit(D/rms,Z)
    return dict(mean=sc.mean_.tolist(),scale=sc.scale_.tolist(),individual=ind.coef_[0].tolist(),intercept=float(ind.intercept_[0]),rms=rms.tolist(),pair=pair.coef_[0].tolist())
def predict(rows,m):
    out=[]
    for p,a,b,d,y in rows:
        ia=float(np.dot((a-m['mean'])/m['scale'],m['individual'])+m['intercept']);ib=float(np.dot((b-m['mean'])/m['scale'],m['individual'])+m['intercept'])
        pair=float(np.dot(d/m['rms'],m['pair']))
        out.append(dict(id=pid(p),row_ids=[h(r['unique_id']) for r in p],source=[h(r['evidence']) for r in p],label=y,a=a.tolist(),b=b.tolist(),diff=d.tolist(),individual=[ia,ib],logits={'lexical':float(a[3]-b[3]),'individual':ia-ib,'pair':pair},reverse={'lexical':float(b[3]-a[3]),'individual':ib-ia,'pair':-pair}))
    return out
def calibrate(rows,key):
    candidates=[]
    for t in THRESHOLDS:
        accepted=[r for r in rows if r['logits'][key]!=0 and float(sigmoid(abs(r['logits'][key])))>=t]
        correct=sum((r['logits'][key]>0)==bool(r['label']) for r in accepted)
        if correct>=50 and correct/max(1,len(accepted))>=.9:candidates.append((len(accepted),-t))
    return -max(candidates)[1] if candidates else None
def run(path,out):
    start=time.perf_counter();selected,lineage=select(path);selection_s=time.perf_counter()-start
    assert selected['train'] and selected['cal'] and selected['test']
    t=time.perf_counter();mx={k:matrix(v) for k,v in selected.items()};feature_s=time.perf_counter()-t
    t=time.perf_counter();model=fit(mx['train']);fit_s=time.perf_counter()-t
    t=time.perf_counter();rows={k:predict(v,model) for k,v in mx.items()};gates={k:calibrate(rows['cal'],k) for k in ('individual','pair')};predict_s=time.perf_counter()-t
    out.mkdir(parents=True,exist_ok=True);(out/'receipt.json').write_text(json.dumps({'lineage':lineage,'model':model,'rows':rows,'thresholds':gates},separators=(',',':'))+'\n')
    (out/'timing.json').write_text(json.dumps({'selection_s':selection_s,'features_s':feature_s,'fit_s':fit_s,'predict_s':predict_s,'elapsed_s':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('assets',type=Path);a.add_argument('out',type=Path);p=a.parse_args();run(p.assets,p.out)
