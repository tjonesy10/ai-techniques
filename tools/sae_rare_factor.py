"""X100: known positive sparse factor recovery. Synthetic only."""
import argparse,hashlib,json,resource,time
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
import torch
from torch import nn
from torch.nn import functional as F
D=32;M=64;K=3
def data(seed,regime):
    rng=np.random.default_rng(seed);W=rng.normal(size=(D,M));W/=np.linalg.norm(W,axis=0)
    rng=np.random.default_rng(seed+(1000 if regime=='uniform' else 2000))
    w=np.ones(M) if regime=='uniform' else np.r_[np.full(16,4.),np.ones(32),np.full(16,.2)]
    w=w/w.sum();seen=set();X=[];Z=[];groups=[]
    while len(X)<5120:
        support=tuple(sorted(rng.choice(M,size=3,replace=False,p=w).tolist()))
        if support in seen:continue
        seen.add(support);groups.append(support)
        z=np.zeros(M);z[list(support)]=rng.uniform(.5,1.5,3)
        X.append(W@z+rng.normal(0,.02,D));Z.append(z)
    return W.astype(np.float32),np.asarray(X,dtype=np.float32),np.asarray(Z,dtype=np.float32),np.asarray(groups,dtype=np.int16)
class SAE(nn.Module):
    def __init__(self,seed):
        super().__init__();torch.manual_seed(seed)
        q=torch.randn(D,M);q=F.normalize(q,dim=0)
        self.encoder=nn.Linear(D,M);self.decoder=nn.Linear(M,D)
        with torch.no_grad():
            self.encoder.weight.copy_(q.T);self.decoder.weight.copy_(q)
            self.encoder.bias.zero_();self.decoder.bias.zero_()
    def encode(self,x,top):
        z=F.relu(self.encoder(x))
        if top:
            val,idx=torch.topk(z,K,dim=1)
            z=torch.zeros_like(z).scatter(1,idx,val)
        return z
    def forward(self,x,top):
        z=self.encode(x,top);return z,self.decoder(z)
def fit(x,seed,kind):
    model=SAE(seed);st=time.perf_counter()
    if kind=='random':return model,0.
    optimizer=torch.optim.AdamW(model.parameters(),lr=.001,weight_decay=0)
    rng=np.random.default_rng(seed)
    v=torch.from_numpy(x)
    for ep in range(50):
        for start in range(0,len(v),128):
            if start==0:order=rng.permutation(len(v))
            batch=v[order[start:start+128]]
            z,rec=model(batch,kind=='topk')
            loss=F.mse_loss(rec,batch)+(0 if kind=='topk' else .005*z.sum(1).mean())
            optimizer.zero_grad(set_to_none=True);loss.backward();optimizer.step()
            with torch.no_grad():model.decoder.weight.copy_(F.normalize(model.decoder.weight,dim=0))
    return model,time.perf_counter()-st
def weights(m):
    return {k:v.detach().numpy().copy() for k,v in m.state_dict().items()}
def pursuit(x,w):
    residual=x.copy();z=np.zeros((len(x),M),dtype=np.float32);mask=np.zeros_like(z,dtype=bool)
    for _ in range(K):
        score=residual@w;score[mask]=-np.inf
        j=np.argmax(score,axis=1);coef=np.maximum(score[np.arange(len(x)),j],0.)
        z[np.arange(len(x)),j]=coef;mask[np.arange(len(x)),j]=True
        residual-=coef[:,None]*w[:,j].T
    return z,z@w.T
def metrics(x,z,rec,ztrue,w,true_w):
    mse=float(np.mean((rec-x)**2));ev=1-float(np.sum((rec-x)**2)/np.sum((x-x.mean(0))**2))
    info=dict(mse=mse,ev=ev,nnz=float(np.count_nonzero(z,axis=1).mean()),
              dead=int(np.sum(np.count_nonzero(z,axis=0)==0)),
              mean_code_bytes_est=float(np.count_nonzero(z,axis=1).mean()*6))
    if w is None:return info
    cosine=(w/np.linalg.norm(w,axis=0)) .T @true_w
    pred,truth=linear_sum_assignment(-cosine)
    perm=np.empty(M,dtype=int);perm[pred]=truth;cc=cosine[pred,truth];faith=cc>.8
    mapped=np.zeros_like(z,dtype=bool);mapped[:,perm]=z>0
    faithful=np.zeros_like(mapped);faithful[:,perm[faith]]=z[:,faith]>0
    target=ztrue>0
    def f1(p):
        tp=int(np.count_nonzero(p&target));fp=int(np.count_nonzero(p&~target));fn=int(np.count_nonzero(~p&target))
        return 2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else 0.
    rare=np.any(target[:,48:],axis=1);guess=np.any(faithful[:,48:],axis=1)
    tp=int(np.sum(rare&guess));tn=int(np.sum(~rare&~guess));fp=int(np.sum(~rare&guess));fn=int(np.sum(rare&~guess))
    info.update(recovery=int(faith.sum()),common_recovery=int(np.sum(faith&(perm<16))),
                middle_recovery=int(np.sum(faith&(perm>=16)&(perm<48))),rare_recovery=int(np.sum(faith&(perm>=48))),
                cosine_mean=float(cc.mean()),mapping=perm.tolist(),cosines=cc.tolist(),
                support_f1=f1(mapped),faithful_support_f1=f1(faithful),
                rare_balanced_accuracy=.5*(tp/(tp+fn)+tn/(tn+fp)),
                rare_precision=tp/(tp+fp) if tp+fp else 0.,rare_recall=tp/(tp+fn),
                rare_confusion=[tp,tn,fp,fn])
    return info
def main():
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True)
    start=time.perf_counter();summary={}
    for seed in range(10000,10003):
        for regime in ('uniform','skew'):
            key=f'{seed}-{regime}';st=time.perf_counter();true_w,x,z,groups=data(seed,regime);ds=time.perf_counter()-st
            train,test=x[:4096],x[4096:];zt=z[4096:]
            saved={'true_w':true_w,'x':x,'z':z,'groups':groups};arms={};models={}
            for kind in ('random','topk','l1'):
                m,fit_s=fit(train,seed,kind);models[kind]=m;w=weights(m)
                for k,v in w.items():saved[kind+'_'+k]=v
                name=kind
                modes=[(name,kind!='l1')]+([('l1-top3',True)] if kind=='l1' else [])
                for label,top in modes:
                    st=time.perf_counter()
                    with torch.inference_mode():zc,rec=m(torch.from_numpy(test),top);zc=zc.numpy();rec=rec.numpy()
                    score=time.perf_counter()-st
                    saved[label+'_code']=zc;saved[label+'_rec']=rec
                    r=metrics(test,zc,rec,zt,w['decoder.weight'],true_w)
                    r.update(fit_s=fit_s,score_s=score,model_bytes=sum(v.nbytes for v in w.values()))
                    arms[label]=r
            for label,w in [('random-pursuit',weights(models['random'])['decoder.weight']),('topk-pursuit',weights(models['topk'])['decoder.weight']),('oracle-pursuit',true_w)]:
                st=time.perf_counter();zc,rec=pursuit(test,w);score=time.perf_counter()-st
                saved[label+'_code']=zc;saved[label+'_rec']=rec
                r=metrics(test,zc,rec,zt,w,true_w);r.update(fit_s=arms['topk']['fit_s'] if label=='topk-pursuit' else 0,score_s=score,model_bytes=w.nbytes);arms[label]=r
            st=time.perf_counter();rec=zt@true_w.T;score=time.perf_counter()-st
            saved['oracle-code_code']=zt;saved['oracle-code_rec']=rec
            r=metrics(test,zt,rec,zt,true_w,true_w);r.update(fit_s=0,score_s=score,model_bytes=true_w.nbytes);arms['oracle-code']=r
            st=time.perf_counter();mean=train.mean(0);_,_,vh=np.linalg.svd(train-mean,full_matrices=False);q=vh[:3].T.copy();fit_s=time.perf_counter()-st
            st=time.perf_counter();zc=(test-mean)@q;rec=zc@q.T+mean;score=time.perf_counter()-st
            saved['pca_mean']=mean;saved['pca_q']=q;saved['pca_code']=zc;saved['pca_rec']=rec
            r=metrics(test,zc,rec,zt,None,true_w);r.update(fit_s=fit_s,score_s=score,model_bytes=q.nbytes+mean.nbytes);arms['pca']=r
            st=time.perf_counter();np.savez_compressed(a.out/(key+'.npz'),**saved);save_s=time.perf_counter()-st
            summary[key]=dict(data_s=ds,save_s=save_s,train_frequencies=np.count_nonzero(z[:4096],axis=0).tolist(),
              test_frequencies=np.count_nonzero(zt,axis=0).tolist(),arms=arms)
            print(key,[(k,round(v['ev'],3),v.get('rare_recovery')) for k,v in arms.items()],flush=True)
    out=dict(worlds=summary,elapsed_s=time.perf_counter()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (a.out/'summary.json').write_text(json.dumps(out,separators=(',',':')))
if __name__=='__main__':main()
