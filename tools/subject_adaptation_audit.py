"""X94 independent partition and primal score audit; never imports candidate."""
import copy, hashlib, io, json, sys, zipfile
import numpy as np
from sklearn.linear_model import LogisticRegression

def data(path):
    with zipfile.ZipFile(path) as a:
        inner=[n for n in a.namelist() if n.endswith('UCI HAR Dataset.zip')]
        z=zipfile.ZipFile(io.BytesIO(a.read(inner[0]))) if inner else a
        hashes={}; ans={}
        for split in ('train','test'):
            for key in ('X','y','subject'):
                n=next(n for n in z.namelist() if n.endswith(f'/{split}/{key}_{split}.txt'))
                raw=z.read(n); hashes[f'{split}/{key}']=hashlib.sha256(raw).hexdigest()
                ans[split,key]=np.array([[float(v) for v in l.split()] for l in raw.decode().splitlines()]) if key=='X' else np.array([int(l) for l in raw.decode().splitlines()])
        return ans,hashes
def verify(path,r,controls=True):
    d,hashes=data(path); assert hashes==r['source_sha256']
    x=d['train','X']; test=d['test','X']; y=d['train','y']; qy=d['test','y']; st=d['train','subject']; sq=d['test','subject']
    assert set(st)==set(r['train_subjects']) and set(sq)==set(r['test_subjects']) and not set(st)&set(sq)
    assert (len(y),len(qy))==(r['train_n'],r['test_n'])
    mean=x.sum(0)/len(x); sd=np.sqrt(((x-mean)**2).sum(0)/len(x)); sd[sd==0]=1
    tr=np.c_[(x-mean)/sd,np.ones(len(x))]; te=np.c_[(test-mean)/sd,np.ones(len(test))]
    oh=(y[:,None]==np.arange(1,7)).astype(float)
    w=np.array(r['global_ridge']); lr=np.array(r['global_logistic'])
    assert hashlib.sha256(w.tobytes()).hexdigest()==r['global_ridge_hash']
    assert np.max(np.abs((tr.T@tr+np.eye(tr.shape[1]))@w-tr.T@oh))<1e-6
    clf=LogisticRegression(C=1,max_iter=1000,solver='lbfgs').fit(tr[:,:-1],y)
    assert np.allclose(lr,np.vstack((clf.coef_.T,clf.intercept_)),atol=1e-8)
    groups={(int(s),c):[i for i,(ss,cc) in enumerate(zip(sq,qy)) if ss==s and cc==c] for s in set(sq) for c in range(1,7)}
    excluded=[[s,[len(groups[s,c]) for c in range(1,7)]] for s in sorted(set(map(int,sq))) if any(len(groups[s,c])<=22 for c in range(1,7))]
    assert excluded==r['excluded']
    expected={(s,d,k) for s in set(map(int,sq))-{a[0] for a in excluded} for d in ('first','last') for k in (1,5,20)}
    seen=set(); scores={}; checked=0
    for row in r['rows']:
        s,direction,k=(row['subject'],row['direction'],row['k']); key=(s,direction,k); assert key in expected and key not in seen; seen.add(key)
        g=[groups[s,c][::1 if direction=='first' else -1] for c in range(1,7)]
        a=[i for z in g for i in z[:k]]; b=[i for z in g for i in z[22:]]
        assert a==row['support'] and b==row['query'] and not set(a)&set(b)
        A=te[a]; B=te[b]; Y=(qy[a,None]==np.arange(1,7)).astype(float)
        # Independent primal normal equations; candidate uses support-space solve.
        gram=A.T@A+np.eye(A.shape[1]); error=Y-A@w
        local=np.linalg.solve(gram,A.T@Y)
        adapt=np.linalg.solve(gram,A.T@error)
        centers=np.array([A[qy[a]==c].mean(0) for c in range(1,7)])
        calc={'global_ridge':B@w,'global_logistic':B@lr,'local_ridge':B@local,'centroid':-((B[:,None,:]-centers[None,:,:])**2).sum(2),'bias':B@w+error.mean(0),'residual':B@w+B@adapt}
        assert set(calc)==set(row['predictions'])
        outcome={}
        for m,p in calc.items():
            pred=p.argmax(1)+1
            assert np.array_equal(pred,row['predictions'][m]),(key,m)
            outcome[m]=int(np.sum(pred==qy[b])); checked+=len(b)
        scores['/'.join(map(str,key))]={'n':len(b),'correct':outcome}
    assert seen==expected
    return {'scores':scores,'predictions_checked':checked,'subjects':sorted({s for s,_,_ in seen}),'excluded':excluded}
if __name__=='__main__':
    path,receipt,out=sys.argv[1:]; r=json.load(open(receipt)); result=verify(path,r)
    # Tampered receipt controls are rejected by independently computed invariants.
    failures=[]
    for name in ('prediction','support','query','source','weight','missing'):
        bad=copy.deepcopy(r)
        if name=='prediction': bad['rows'][0]['predictions']['residual'][0]=bad['rows'][0]['predictions']['residual'][0]%6+1
        elif name=='support': bad['rows'][0]['support'][0]=bad['rows'][0]['query'][0]
        elif name=='query': bad['rows'][0]['query'][0]=bad['rows'][0]['support'][0]
        elif name=='source': bad['source_sha256']['train/X']='bad'
        elif name=='weight': bad['global_ridge'][0][0]+=1
        else: bad['rows'].pop()
        try: verify(path,bad)
        except AssertionError: failures.append(name)
        else: raise RuntimeError('accepted '+name)
    result['rejected_controls']=failures
    json.dump(result,open(out,'w'),separators=(',',':'))
