"""Frozen X96: binary sparse teacher and small word-only student."""
import hashlib,json,re,sys,time,zipfile
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.sparse import hstack
from sklearn.feature_extraction.text import HashingVectorizer

HASH="7d039a24a6083ed9ef0f806ebad56bbb976e3aeb8de05669173bfdc4996c239d"
def load(path):
    raw=zipfile.ZipFile(path).read("SMSSpamCollection")
    assert hashlib.sha256(raw).hexdigest()==HASH
    rows=[line.split("\t",1) for line in raw.decode("utf-8").splitlines() if line.strip()]
    assert all(label in ("ham","spam") for label,_ in rows)
    texts=[text for _,text in rows];y=np.array([label=="spam" for label,_ in rows],dtype=float)
    keys=[hashlib.sha256(re.sub(r"\W+"," ",re.sub(r"\d+","0",s.casefold())).strip().encode()).hexdigest() for s in texts]
    test=np.array([int(k,16)%5==0 for k in keys])
    return texts,y,keys,test

def features(texts,rich=False):
    if not rich:return HashingVectorizer(n_features=2048,alternate_sign=False,ngram_range=(1,1)).transform(texts).tocsr()
    word=HashingVectorizer(n_features=8192,alternate_sign=False,ngram_range=(1,2)).transform(texts)
    char=HashingVectorizer(n_features=32768,alternate_sign=False,analyzer="char",ngram_range=(3,5)).transform(texts)
    return hstack([word,char],format="csr")

def fit(X,target,weights):
    def objective(w):
        z=X@w[:-1]+w[-1];p=expit(z);res=weights*(p-target)/len(target)
        return float(np.mean(weights*(np.logaddexp(0,z)-target*z))+.00005*np.dot(w[:-1],w[:-1])), np.r_[X.T@res+.0001*w[:-1],res.sum()]
    out=minimize(objective,np.zeros(X.shape[1]+1),jac=True,method="L-BFGS-B",options=dict(maxiter=300,ftol=1e-12,gtol=1e-7))
    return out.x,dict(iterations=int(out.nit),success=bool(out.success),gradient_max=float(np.max(np.abs(objective(out.x)[1]))))

def metrics(y,p):
    label=p>=.5;positive=y==1;negative=~positive
    tp=int(np.sum(label&positive));tn=int(np.sum(~label&negative));fp=int(np.sum(label&negative));fn=int(np.sum(~label&positive))
    gate=(p>=.9)|(p<=.1);posgate=positive&gate;neggate=negative&gate
    return dict(tp=tp,tn=tn,fp=fp,fn=fn,accuracy=(tp+tn)/len(y),balanced=(tp/(tp+fn)+tn/(tn+fp))/2,fpr=fp/(tn+fp),fnr=fn/(tp+fn),precision=tp/(tp+fp) if tp+fp else None,brier=float(np.mean((p-y)**2)),coverage=float(gate.mean()),accepted_accuracy=float((label[gate]==y[gate]).mean()) if gate.any() else None,accepted_balanced=float(((label[posgate]).mean()+(~label[neggate]).mean())/2) if posgate.any() and neggate.any() else None)

def run(path):
    t={};start=time.perf_counter();texts,y,keys,test=load(path);train=~test
    traintext=[v for v,b in zip(texts,train) if b];testtext=[v for v,b in zip(texts,test) if b]
    masked=[re.sub(r"\d+","0",v) for v in testtext];trainy=y[train];testy=y[test];weight=len(trainy)/(2*np.bincount(trainy.astype(int))[trainy.astype(int)])
    timing={};models={};convergence={};pred={};scores={}
    t["load"]=time.perf_counter()-start
    start=time.perf_counter();rich=features(traintext,True);t["teacher_features"]=time.perf_counter()-start
    start=time.perf_counter();models["teacher"],convergence["teacher"]=fit(rich,trainy,weight);t["teacher_fit"]=time.perf_counter()-start
    start=time.perf_counter();teacher=expit(rich@models["teacher"][:-1]+models["teacher"][-1]);t["teacher_cache"]=time.perf_counter()-start
    start=time.perf_counter();small=features(traintext);t["student_features"]=time.perf_counter()-start
    for name,target in [("hard",trainy),("smooth",.9*trainy+.05),("distill",.5*trainy+.5*teacher)]:
        start=time.perf_counter();models[name],convergence[name]=fit(small,target,weight);t[name+"_fit"]=time.perf_counter()-start
    for variant,tx in [("clean",testtext),("masked",masked)]:
        pred[variant]={};scores[variant]={}
        for name,w in models.items():
            vals=[]
            for _ in range(5):
                start=time.perf_counter();p=expit(features(tx,name=="teacher")@w[:-1]+w[-1]);vals.append(time.perf_counter()-start)
            timing[variant+"/"+name]=float(np.median(vals));pred[variant][name]=p.tolist();scores[variant][name]=metrics(testy,p)
        scores[variant]["majority"]=metrics(testy,np.zeros(len(testy)))
    groups={}
    for k,v in zip(keys,y):groups.setdefault(k,set()).add(v)
    paired={}
    for variant in pred:
        a=np.array(pred[variant]["distill"])>=.5;b=np.array(pred[variant]["hard"])>=.5
        paired[variant]=[int(np.sum((a==testy)&(b!=testy))),int(np.sum((a!=testy)&(b==testy)))]
    receipt=dict(n=len(y),train_n=int(train.sum()),test_n=int(test.sum()),train_labels=np.bincount(trainy.astype(int)).tolist(),test_labels=np.bincount(testy.astype(int)).tolist(),train_groups=len(set(np.array(keys)[train])),test_groups=len(set(np.array(keys)[test])),conflicting_groups=sum(len(v)>1 for v in groups.values()),test_ids=np.flatnonzero(test).tolist(),test_labels_rows=testy.astype(int).tolist(),predictions=pred,models={k:v.tolist() for k,v in models.items()},convergence=convergence,scores=scores,paired=paired,payload={k:v.nbytes for k,v in models.items()})
    return receipt,dict(fit=t,inference=timing)

if __name__=="__main__":
    r,t=run(sys.argv[1])
    json.dump(r,open(sys.argv[2],"w"),sort_keys=True,separators=(",",":"))
    json.dump(t,open(sys.argv[3],"w"),sort_keys=True)
