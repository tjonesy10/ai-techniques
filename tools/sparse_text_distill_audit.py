"""X96 independent partition, dot-product, gradient and metric audit."""
import collections,copy,hashlib,json,math,re,sys,zipfile
import numpy as np
from sklearn.feature_extraction.text import HashingVectorizer
from scipy.sparse import hstack
def reconstruct(path):
    raw=zipfile.ZipFile(path).read("SMSSpamCollection")
    assert hashlib.sha256(raw).hexdigest()=="7d039a24a6083ed9ef0f806ebad56bbb976e3aeb8de05669173bfdc4996c239d"
    lines=[s.split("\t",1) for s in raw.decode("utf-8").splitlines() if s.strip()]
    texts=[s for _,s in lines];labels=[int(l=="spam") for l,_ in lines];groups=[]
    for s in texts:
        canonical=" ".join(re.findall(r"\w+",re.sub(r"\d+","0",s.casefold())))
        groups.append(hashlib.sha256(canonical.encode()).hexdigest())
    train=[i for i,k in enumerate(groups) if int(k,16)%5!=0];test=[i for i,k in enumerate(groups) if int(k,16)%5==0]
    assert not set(groups[i] for i in train)&set(groups[i] for i in test)
    return texts,np.array(labels),groups,train,test
def matrix(texts,rich):
    if not rich:return HashingVectorizer(n_features=2048,alternate_sign=False).transform(texts).tocsr()
    return hstack([HashingVectorizer(n_features=8192,alternate_sign=False,ngram_range=(1,2)).transform(texts),HashingVectorizer(n_features=32768,alternate_sign=False,ngram_range=(3,5),analyzer="char").transform(texts)],format="csr")
def probs(X,w):
    out=[]
    for i in range(X.shape[0]):
        a,b=X.indptr[i:i+2]
        z=math.fsum(float(X.data[j])*w[X.indices[j]] for j in range(a,b))+w[-1]
        out.append(1/(1+math.exp(-z)))
    return np.array(out)
def audit(r,path):
    text,y,groups,train,test=reconstruct(path)
    assert r["n"]==len(y) and r["train_n"]==len(train) and r["test_n"]==len(test) and r["test_ids"]==test
    assert r["test_labels_rows"]==y[test].tolist()
    assert r["train_labels"]==np.bincount(y[train]).tolist() and r["test_labels"]==np.bincount(y[test]).tolist()
    g=collections.defaultdict(set)
    for key,lab in zip(groups,y):g[key].add(lab)
    assert r["conflicting_groups"]==sum(len(v)>1 for v in g.values()) and r["train_groups"]==len({groups[i] for i in train}) and r["test_groups"]==len({groups[i] for i in test})
    tr=[text[i] for i in train];te=[text[i] for i in test];weights={k:np.array(v) for k,v in r["models"].items()}
    assert set(weights)=={"teacher","hard","smooth","distill"}
    train_mats={True:matrix(tr,True),False:matrix(tr,False)}
    train_probs={k:probs(train_mats[k=="teacher"],v) for k,v in weights.items()}
    targets={"teacher":y[train],"hard":y[train],"smooth":.9*y[train]+.05,"distill":.5*y[train]+.5*train_probs["teacher"]}
    count=collections.Counter(y[train]);gradient={}
    for k,w in weights.items():
        X=train_mats[k=="teacher"];res=np.array([(p-t)/(2*count[lab]) for p,t,lab in zip(train_probs[k],targets[k],y[train])])
        grad=np.r_[X.T@res+.0001*w[:-1],sum(res)];gradient[k]=float(np.max(np.abs(grad)))
        assert gradient[k]<1e-5 and abs(gradient[k]-r["convergence"][k]["gradient_max"])<1e-10 and r["payload"][k]==w.nbytes
    checks=0
    for variant,tx in [("clean",te),("masked",[re.sub(r"\d+","0",s) for s in te])]:
        matrices={True:matrix(tx,True),False:matrix(tx,False)}
        pred={}
        for k,w in weights.items():
            p=probs(matrices[k=="teacher"],w);assert np.max(np.abs(p-r["predictions"][variant][k]))<1e-10;pred[k]=p;checks+=len(p)
        pred["majority"]=np.zeros(len(test))
        for k,p in pred.items():
            lab=y[test];counts=collections.Counter(zip(lab,p>=.5));tp=counts[1,True];tn=counts[0,False];fp=counts[0,True];fn=counts[1,False]
            saved=r["scores"][variant][k];assert (tp,tn,fp,fn)==(saved["tp"],saved["tn"],saved["fp"],saved["fn"])
            gate=(p>=.9)|(p<=.1);positive=(lab==1)&gate;negative=(lab==0)&gate
            vals=dict(accuracy=(tp+tn)/len(lab),balanced=(tp/(tp+fn)+tn/(tn+fp))/2,fpr=fp/(tn+fp),fnr=fn/(tp+fn),precision=tp/(tp+fp) if tp+fp else None,brier=sum((float(a)-int(b))**2 for a,b in zip(p,lab))/len(lab),coverage=sum(gate)/len(lab),accepted_accuracy=sum((p[gate]>=.5)==lab[gate])/sum(gate) if gate.any() else None,accepted_balanced=(sum(p[positive]>=.5)/sum(positive)+sum(p[negative]<.5)/sum(negative))/2 if positive.any() and negative.any() else None)
            for name,v in vals.items():
                if v is None:assert saved[name] is None
                else:assert abs(v-saved[name])<1e-10
        a=pred["distill"]>=.5;b=pred["hard"]>=.5;lab=y[test]
        assert r["paired"][variant]==[int(sum((a==lab)&(b!=lab))),int(sum((a!=lab)&(b==lab)))]
    return dict(predictions_checked=checks,gradient_max=gradient)
if __name__=="__main__":
    r=json.load(open(sys.argv[2]));out=audit(r,sys.argv[1]);rejected=[]
    for name in ("weights","prediction","row","split","label"):
        x=copy.deepcopy(r)
        if name=="weights":x["models"]["hard"][-1]+=1
        elif name=="prediction":x["predictions"]["clean"]["hard"][0]+=.1
        elif name=="row":x["test_ids"][0]=-1
        elif name=="split":x["train_n"]+=1
        elif name=="label":x["test_labels_rows"][0]^=1
        try:audit(x,sys.argv[1])
        except AssertionError:rejected.append(name)
        else:raise AssertionError(name)
    out["rejected"]=rejected;print(json.dumps(out))
