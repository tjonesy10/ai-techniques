"""X94 frozen candidate: supervised personalization on UCI HAR."""
import hashlib, io, json, sys, time, zipfile
import numpy as np
from sklearn.linear_model import LogisticRegression

def sha(b): return hashlib.sha256(b).hexdigest()
def load(path):
    with zipfile.ZipFile(path) as outer:
        inner=[p for p in outer.namelist() if p.endswith('UCI HAR Dataset.zip')]
        z=zipfile.ZipFile(io.BytesIO(outer.read(inner[0]))) if inner else outer
        hashes={}; ds=[]
        for split in ('train','test'):
            arrays=[]
            for key in ('X','y','subject'):
                suffix=f'/{split}/{key}_{split}.txt'
                name=next(p for p in z.namelist() if p.endswith(suffix))
                b=z.read(name); hashes[f'{split}/{key}']=sha(b)
                arrays.append(np.loadtxt(io.BytesIO(b), dtype=float if key=='X' else int))
            ds.append(arrays)
        return ds,hashes
def ridge(x,y):
    return np.linalg.solve(x.T@x+np.eye(x.shape[1]),x.T@y)
def dual(x,y):
    return x.T@np.linalg.solve(x@x.T+np.eye(len(x)),y)
def main(path, output):
    ((xt,yt,st),(xq,yq,sq)), hashes=load(path)
    assert not set(st)&set(sq)
    assert xt.shape[1]==xq.shape[1]==561
    mu=xt.mean(0); sd=xt.std(0); sd[sd==0]=1
    tr=np.column_stack(((xt-mu)/sd,np.ones(len(xt))))
    ts=np.column_stack(((xq-mu)/sd,np.ones(len(xq))))
    one=np.eye(6)
    t=time.perf_counter(); w=ridge(tr,one[yt-1]); t_ridge=time.perf_counter()-t
    t=time.perf_counter(); clf=LogisticRegression(C=1,max_iter=1000,solver='lbfgs').fit(tr[:,:-1],yt)
    t_lr=time.perf_counter()-t
    assert not np.any(clf.n_iter_>=1000)
    lr=np.vstack((clf.coef_.T,clf.intercept_))
    w_hash=sha(w.tobytes()); rows=[]; timing=[]; exclusions=[]
    for subject in sorted(set(sq)):
        cells=[np.flatnonzero((sq==subject)&(yq==c)) for c in range(1,7)]
        if any(len(a)<=22 for a in cells):
            exclusions.append([int(subject),[len(a) for a in cells]]); continue
        for direction in ('first','last'):
            ordered=[a if direction=='first' else a[::-1] for a in cells]
            query=np.concatenate([a[22:] for a in ordered])
            q=ts[query]; truth=yq[query]
            for k in (1,5,20):
                support=np.concatenate([a[:k] for a in ordered]); s=ts[support]; y=one[yq[support]-1]
                assert not set(support)&set(query)
                t=time.perf_counter(); local=dual(s,y); t_local=time.perf_counter()-t
                t=time.perf_counter(); residual=y-s@w; adapter=dual(s,residual); t_adapt=time.perf_counter()-t
                t=time.perf_counter(); bias=residual.mean(0); t_bias=time.perf_counter()-t
                t=time.perf_counter(); centers=np.stack([s[yq[support]==c].mean(0) for c in range(1,7)]); t_cent=time.perf_counter()-t
                methods={'global_ridge':lambda:q@w,'global_logistic':lambda:q@lr,'local_ridge':lambda:q@local,'centroid':lambda:-(q*q).sum(1)[:,None]+2*q@centers.T-(centers*centers).sum(1),'bias':lambda:q@w+bias,'residual':lambda:q@(w+adapter)}
                predictions={}; infer={}
                for name, fn in methods.items():
                    t=time.perf_counter(); pred=fn().argmax(1)+1; infer[name]=time.perf_counter()-t
                    predictions[name]=pred.tolist()
                rows.append({'subject':int(subject),'direction':direction,'k':k,'support':support.tolist(),'query':query.tolist(),'predictions':predictions})
                timing.append({'subject':int(subject),'direction':direction,'k':k,'fit':{'local_ridge':t_local,'residual':t_adapt,'bias':t_bias,'centroid':t_cent},'infer':infer})
    assert sha(w.tobytes())==w_hash
    receipt={'source_sha256':hashes,'train_subjects':sorted(map(int,set(st))),'test_subjects':sorted(map(int,set(sq))),'train_n':len(yt),'test_n':len(yq),'excluded':exclusions,'global_ridge':w.tolist(),'global_logistic':lr.tolist(),'global_ridge_hash':w_hash,'rows':rows}
    with open(output,'w') as f: json.dump(receipt,f,separators=(',',':'))
    with open(output+'.timing','w') as f: json.dump({'global_fit':{'ridge':t_ridge,'logistic':t_lr},'local':timing,'payload_bytes':{'base_ridge':w.nbytes,'base_logistic':lr.nbytes,'residual':w.nbytes,'bias':6*8,'local_ridge':w.nbytes,'centroid':6*562*8}},f)
if __name__=='__main__': main(*sys.argv[1:])
