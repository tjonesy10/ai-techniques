"""Bayesian Laplace last-layer over frozen neural ranking features."""
import argparse,json,hashlib,pathlib,resource,time,math
import numpy as np
from scipy.special import expit
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer
from tools import x136_run as base
from tools.x138_audit import select as x138_select
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def fresh(assets,old1,old2):
    excluded={r['id'] for r in read(old1)['methods']['lexical']['ranked']}|{r['id'] for r in read(old2)['rows']}|{r[0] for r in x138_select(assets,old1,old2)[0]}
    answers={r['id']:r['ground_truth'] for r in base.load(assets/'answers.json')};out=[];counts={}
    for cohort,filename in [('relevant','multiple.json'),('irrelevant','irrelevance.json')]:
        eligible=[]
        for r in base.load(assets/filename):
            if r['id'] in excluded:continue
            fs=r['function'];q=r['question']
            if len(q)!=1 or len(q[0])!=1 or q[0][0].get('role')!='user' or not isinstance(q[0][0].get('content'),str):continue
            if len(fs)<(2 if cohort=='relevant' else 1):continue
            if any(not isinstance(f.get('name'),str) or not f['name'] or not isinstance(f.get('description'),str) or not isinstance(f.get('parameters'),dict) for f in fs):continue
            names=[f['name'] for f in fs]
            if len(names)!=len(set(names)):continue
            target=None
            if cohort=='relevant':
                a=answers.get(r['id'],[])
                if len(a)!=1 or len(a[0])!=1:continue
                target=next(iter(a[0]))
                if target not in names:continue
            docs=[]
            for f in fs:
                props=f['parameters'].get('properties',{})
                if not isinstance(props,dict):props={}
                desc=[base.name_text(k)+' '+str(v.get('description','') if isinstance(v,dict) else '') for k,v in props.items()]
                docs.append(base.trunc(' '.join([base.name_text(f['name']),f['description'],*desc])))
            eligible.append(dict(id=r['id'],question=base.trunc(q[0][0]['content']),names=names,docs=docs,target=target,cohort=cohort,split='fresh'))
        eligible.sort(key=lambda r:hashlib.sha256(('X139:'+r['id']).encode()).hexdigest())
        counts[cohort]=len(eligible);assert len(eligible)>=128;out.extend(eligible[:128])
    return out,counts
def flatten(rows):
    docs=[];loc=[]
    for r in rows:
        a=len(docs);docs.extend(r['docs']);loc.append((a,len(docs)))
    return docs,[r['question'] for r in rows],loc
def lex(old,docs,queries,locations):
    t=time.perf_counter();scores=np.zeros(len(docs),np.float64)
    for kwargs in (dict(ngram_range=(1,2),token_pattern=r'(?u)\b\w+\b'),dict(analyzer='char',ngram_range=(3,5))):
        v=TfidfVectorizer(dtype=np.float32,**kwargs)
        v.fit(old);x=v.transform(docs);y=v.transform(queries)
        for i,(a,b) in enumerate(locations):scores[a:b]+=.5*(x[a:b]@y[i].T).toarray().ravel()
    return scores,time.perf_counter()-t
def feature(score):
    l=np.array(score['lexical']);m=np.array(score['mini']);h=np.array(score['hybrid']);i=int(np.argmax(h))
    def margin(v):
        v=sorted(v,reverse=True);return float(v[0]-v[1]) if len(v)>1 else 0.
    return [math.log1p(len(h)),float(h[i]),margin(h),float(l[i]),margin(l),float(m[i]),margin(m),float(np.argmax(l)==i),float(np.argmax(m)==i)],i
def stats(rows,method,threshold):
    acc=[r for r in rows if threshold is not None and r['decision'][method]>=threshold]
    good=sum(r['correct'] for r in acc);irrelevant=sum(r['target'] is None for r in rows);rel=len(rows)-irrelevant
    return dict(accepted=len(acc),correct_accepted=good,wrong_accepted=len(acc)-good,precision=good/len(acc) if acc else None,irrelevance_rejection=1-sum(r['target'] is None for r in acc)/irrelevant if irrelevant else None,coverage=good/rel if rel else None)
def choose(rows,method):
    ok=[]
    for t in sorted({r['decision'][method] for r in rows}):
        s=stats(rows,method,t)
        if s['accepted']>=25 and s['precision']>=.9 and s['irrelevance_rejection']>=.9:ok.append((s['correct_accepted'],s['precision'],t))
    return max(ok)[2] if ok else None
def report(rows):
    methods=('raw','map','mean','lower');out={}
    cal=[r for r in rows if r['split']=='test'];test=[r for r in rows if r['split']=='fresh']
    for k in methods:
        t=choose(cal,k);m=dict(threshold=t,calibration=stats(cal,k,t),test=stats(test,k,t))
        order=sorted(test,key=lambda r:-r['decision'][k])
        m['fixed_coverage']={str(n):{'correct':sum(r['correct'] for r in order[:n]),'risk':1-sum(r['correct'] for r in order[:n])/n} for n in (32,64,128)}
        if k in ('map','mean'):
            y=np.array([r['correct'] for r in test],dtype=float);p=np.clip([r['decision'][k] for r in test],1e-12,1-1e-12)
            m['nll']=float(np.mean(-y*np.log(p)-(1-y)*np.log(1-p)));m['brier']=float(np.mean((y-p)**2))
        novel=[r for r in test if r['novel']]
        m['novel']=dict(n=len(novel),**stats(novel,k,t))
        out[k]=m
    gates={'nll':out['mean']['nll']<=.98*out['map']['nll']}
    for k in ('mean','lower'):
        s=out[k]['test'];gates[k+'_acceptance']=s['accepted']>=25 and s['precision']>=.9 and s['irrelevance_rejection']>=.9 and s['correct_accepted']>=out['map']['test']['correct_accepted']+10
    return out,gates
def main(assets,old1,old2,scores_path,out):
    t=time.perf_counter();summary=read(pathlib.Path('runs/X136-heldout-001/summary.json'))
    assert sha(old1)==summary['receipt_sha256'] and sha(scores_path)==summary['scores_sha256']
    for k,v in read(pathlib.Path('runs/X136-heldout-001/assets.json')).items():assert sha(assets/k)==v['sha256']
    old,_=base.selected(assets);new,counts=fresh(assets,old1,old2);od,_,_=flatten(old);docs,queries,loc=flatten(new)
    prep=time.perf_counter()-t;l,lt=lex(od,docs,queries,loc);m,mt=base.dense(assets,docs,queries,loc)
    fresh_scores=[dict(id=r['id'],names=r['names'],scores={'lexical':l[a:b].tolist(),'mini':m[a:b].tolist(),'hybrid':((l[a:b]+m[a:b])/2).tolist()}) for r,(a,b) in zip(new,loc)]
    dev=read(scores_path);assert [r['id'] for r in old]==[r['id'] for r in dev]
    training_names={n for r in old if r['split']=='calibration' for n in r['names']}
    receipts=[]
    for r,s in zip(old+new,dev+fresh_scores):
        assert s['id']==r['id'] and s['names']==r['names']
        f,i=feature(s['scores'])
        receipts.append(dict(id=r['id'],split=r['split'],target=r['target'],top=r['names'][i],features=f,correct=r['target']==r['names'][i],novel=not bool(set(r['names'])&training_names),scores=s['scores']))
    x=np.array([r['features'] for r in receipts]);y=np.array([r['correct'] for r in receipts]);train=np.array([r['split']=='calibration' for r in receipts])
    tt=time.perf_counter();mu=x[train].mean(0);sd=x[train].std(0);sd[sd==0]=1
    z=np.c_[np.ones(len(x)),(x-mu)/sd];xx=z[train];yy=y[train]
    model=LogisticRegression(C=1,fit_intercept=False,solver='lbfgs',tol=1e-10,max_iter=1000).fit(xx,yy)
    beta=model.coef_[0];p=expit(xx@beta);cov=np.linalg.inv(np.eye(len(beta))+(xx.T*(p*(1-p)))@xx)
    fit_s=time.perf_counter()-tt;tt=time.perf_counter()
    logits=z@beta;var=np.einsum('ij,jk,ik->i',z,cov,z);nodes,w=np.polynomial.hermite.hermgauss(20)
    post=expit(logits[:,None]+np.sqrt(2*var)[:,None]*nodes)@w/np.sqrt(np.pi)
    lower=expit(logits-1.6448536269514722*np.sqrt(var));point=expit(logits)
    for i,r in enumerate(receipts):r['decision']=dict(raw=r['features'][1],map=float(point[i]),mean=float(post[i]),lower=float(lower[i]));r['variance']=float(var[i])
    pred_s=time.perf_counter()-tt
    outcome,gates=report(receipts)
    result=dict(rows=receipts,eligible=counts,mean=mu.tolist(),std=sd.tolist(),beta=beta.tolist(),cov=cov.tolist(),metrics=outcome,gates=gates,train_names=len(training_names),fresh_names=len({n for r in new for n in r['names']}))
    out.mkdir(exist_ok=True,parents=True);(out/'receipt.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    timing=dict(prep_s=prep,lexical_s=lt,mini=mt,fit_s=fit_s,predict_s=pred_s,wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (out/'timing.json').write_text(json.dumps(timing,indent=2)+'\n');print(json.dumps(dict(metrics=outcome,gates=gates,timing=timing),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('assets','old1','old2','scores_path','out'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main(a.assets,a.old1,a.old2,a.scores_path,a.out)
