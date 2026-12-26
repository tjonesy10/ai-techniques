"""Independent NumPy receipt audit for synthetic sparse factor recovery; no training."""
import argparse,copy,hashlib,json,time
from pathlib import Path
import numpy as np
from scipy.optimize import linear_sum_assignment
D=32;N=64
def need(ok,msg):
    if not ok:raise ValueError(msg)
def check_close(actual,expected,msg,atol=2e-5):
    need(np.shape(actual)==np.shape(expected) and np.allclose(actual,expected,rtol=2e-5,atol=atol),msg)
def regenerate(seed,regime):
    source=np.random.default_rng(seed);raw=source.standard_normal((32,64))
    dictionary=raw/np.sqrt(np.sum(raw*raw,axis=0))
    source=np.random.default_rng(seed+(1000 if regime=='uniform' else 2000))
    weights=np.array([1 if regime=='uniform' else (4 if j<16 else 1 if j<48 else .2) for j in range(64)])
    probability=weights/np.sum(weights);groups=[];seen=set();codes=[];obs=[]
    while len(groups)<5120:
        idx=tuple(sorted(source.choice(np.arange(64),3,replace=False,p=probability).tolist()))
        if idx in seen:continue
        seen.add(idx);groups.append(idx)
        coeff=source.uniform(.5,1.5,size=3);latent=np.zeros(64);latent[list(idx)]=coeff
        noisy=np.dot(dictionary,latent)+source.normal(0,.02,size=32)
        codes.append(latent);obs.append(noisy)
    return dictionary.astype(np.float32),np.asarray(obs,dtype=np.float32),np.asarray(codes,dtype=np.float32),np.array(groups,dtype=np.int16)
def enc(x,arr,kind,k):
    w=arr[kind+'_encoder.weight'];b=arr[kind+'_encoder.bias']
    z=np.maximum(x@w.T+b,0)
    if k:
        keep=np.argsort(-z,axis=1,kind='stable')[:,:3]
        u=np.zeros_like(z);np.put_along_axis(u,keep,np.take_along_axis(z,keep,axis=1),axis=1);z=u
    return z,z@arr[kind+'_decoder.weight'].T+arr[kind+'_decoder.bias']
def pursuit(x,w):
    z=np.zeros((len(x),64),dtype=np.float32);r=x.copy();used=np.zeros(z.shape,dtype=bool)
    for _ in range(3):
        proj=np.einsum('nd,dm->nm',r,w,optimize=True)
        j=np.argmax(np.where(used,-np.inf,proj),axis=1);co=np.maximum(proj[np.arange(len(x)),j],0)
        z[np.arange(len(x)),j]=co;used[np.arange(len(x)),j]=True
        r=r-w[:,j].T*co[:,None]
    return z,z@w.T
def score(x,z,rec,truth,w,true_w,m):
    diff=rec.astype(float)-x
    ev=1-np.sum(diff*diff)/np.sum((x.astype(float)-x.astype(float).mean(axis=0))**2)
    need(abs(float(m['mse'])-float(np.mean(diff**2)))<1e-6 and abs(float(m['ev'])-float(ev))<2e-6,'reconstruction metrics')
    nnz=(z!=0).sum(axis=1)
    need(m['dead']==int(np.sum(np.count_nonzero(z,axis=0)==0)) and abs(m['nnz']-float(nnz.mean()))<1e-8,'support count')
    need(abs(m['mean_code_bytes_est']-nnz.mean()*6)<1e-8,'code byte estimate')
    if w is None:return 0
    wf=w.astype(float);wf/=np.linalg.norm(wf,axis=0);tf=true_w.astype(float);tf/=np.linalg.norm(tf,axis=0)
    cos=wf.T@tf;mp=np.array(m['mapping'],dtype=int)
    need(set(mp)==set(range(64)),'not one-to-one')
    row,col=linear_sum_assignment(cos.T,maximize=True)
    cc=cos[np.arange(64),mp]
    need(abs(np.sum(cc)-np.sum(cos.T[row,col]))<1e-5,'suboptimal matching')
    check_close(m['cosines'],cc,'cosines')
    yes=cc>.8
    need(m['recovery']==int(yes.sum()) and m['common_recovery']==int(np.sum(yes & (mp<16))) and m['middle_recovery']==int(np.sum(yes&(mp>=16)&(mp<48))) and m['rare_recovery']==int(np.sum(yes&(mp>=48))),'factor recovery counts')
    need(abs(m['cosine_mean']-cc.mean())<2e-6,'cosine mean')
    present=truth>0;selected=z>0
    mapped=np.zeros_like(present);mapped[:,mp]=selected
    faithful=np.zeros_like(present);faithful[:,mp[yes]]=selected[:,yes]
    def f1(p):
        tp=np.sum(p&present);return float(2*tp/(p.sum()+present.sum()))
    need(abs(m['support_f1']-f1(mapped))<1e-8 and abs(m['faithful_support_f1']-f1(faithful))<1e-8,'support f1')
    y=present[:,48:].any(1);p=faithful[:,48:].any(1)
    tp=int((y&p).sum());tn=int((~y&~p).sum());fp=int((~y&p).sum());fn=int((y&~p).sum())
    need(m['rare_confusion']==[tp,tn,fp,fn],'rare confusion')
    need(abs(m['rare_balanced_accuracy']-.5*(tp/(tp+fn)+tn/(tn+fp)))<1e-8 and abs(m['rare_recall']-tp/(tp+fn))<1e-8,'rare decision metric')
    need(abs(m['rare_precision']-(tp/(tp+fp) if tp+fp else 0.))<1e-8,'rare precision')
    return 64
def audit_world(key,arr,world):
    seed,regime=key.split('-');w,x,z,groups=regenerate(int(seed),regime)
    check_close(arr['true_w'],w,'direction',1e-7);check_close(arr['x'],x,'dense observation',1e-7)
    need(np.array_equal(arr['z'],z),'latent label')
    need(np.array_equal(arr['groups'],groups) and len(set(map(tuple,groups)))==5120,'duplicate/missing group')
    need(np.count_nonzero(z[:4096],axis=0).tolist()==world['train_frequencies'] and np.count_nonzero(z[4096:],axis=0).tolist()==world['test_frequencies'],'frequencies')
    test=x[4096:];zt=z[4096:];count=0;matches=0
    required={'random','topk','l1','l1-top3','random-pursuit','topk-pursuit','oracle-pursuit','oracle-code','pca'}
    need(set(world['arms'])==required,'arm coverage')
    for name,m in world['arms'].items():
        if name in ('random','topk','l1','l1-top3'):
            kind='l1' if name=='l1-top3' else name;dictionary=arr[kind+'_decoder.weight']
            code,rec=enc(test,arr,kind,name!='l1')
            expected_bytes=sum(arr[kind+'_'+p].nbytes for p in ('encoder.weight','encoder.bias','decoder.weight','decoder.bias'))
        elif name.endswith('pursuit'):
            dictionary=w if name=='oracle-pursuit' else arr[name.split('-')[0]+'_decoder.weight']
            code,rec=pursuit(test,dictionary);expected_bytes=dictionary.nbytes
        elif name=='oracle-code':
            dictionary=w;code=zt;rec=code@w.T;expected_bytes=w.nbytes
        elif name=='pca':
            dictionary=None;q=arr['pca_q'];mean=arr['pca_mean']
            # PCA basis and mean agree with independent covariance eigenspace, sign irrelevant.
            check_close(mean,x[:4096].mean(0),'PCA mean')
            cov=np.cov(x[:4096].T);evals,evecs=np.linalg.eigh(cov);u=evecs[:,-3:]
            check_close(q@q.T,u@u.T,'PCA projector',1e-4)
            code=(test-mean)@q;rec=code@q.T+mean;expected_bytes=q.nbytes+mean.nbytes
        check_close(arr[name+'_code'],code,'active code '+name,5e-5)
        check_close(arr[name+'_rec'],rec,'reconstruction '+name,5e-5)
        need(m['model_bytes']==expected_bytes and m['fit_s']>=0 and m['score_s']>=0,'resource metric')
        matches+=score(test,arr[name+'_code'],arr[name+'_rec'],zt,dictionary,w,m)
        count+=len(test)
    return count,matches
def main():
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);p.add_argument('output',type=Path);z=p.parse_args()
    st=time.perf_counter();s=json.loads((z.directory/'summary.json').read_text())
    need(set(s['worlds'])=={f'{seed}-{r}' for seed in range(10000,10003) for r in ('uniform','skew')},'world coverage')
    need(0<s['elapsed_s']<=300 and s['peak_kib']<=3*1024*1024,'resource cap')
    count=matches=0;digests={}
    for key,world in s['worlds'].items():
        path=z.directory/(key+'.npz');a=dict(np.load(path,allow_pickle=False))
        c,m=audit_world(key,a,world);count+=c;matches+=m
        digests[key]=hashlib.sha256(path.read_bytes()).hexdigest()
    key='10000-uniform';original=dict(np.load(z.directory/(key+'.npz'),allow_pickle=False));world=s['worlds'][key]
    controls={'direction':('true_w',(0,0),99),'code':('topk_code',(0,0),99),'output':('topk_rec',(0,0),99),
              'latent':('z',(0,0),99),'duplicate_group':('groups',(0,slice(None)),original['groups'][1])}
    rejected=[]
    for name,(array,idx,val) in controls.items():
        a=original.copy();a[array]=a[array].copy();a[array][idx]=val
        try:audit_world(key,a,world)
        except ValueError:rejected.append(name)
        else:raise ValueError('corruption accepted '+name)
    for name in ('metric','coverage'):
        b=copy.deepcopy(world)
        if name=='metric':b['arms']['topk']['ev']=10
        else:b['arms'].pop('pca')
        try:audit_world(key,original,b)
        except ValueError:rejected.append(name)
        else:raise ValueError('corruption accepted '+name)
    result=dict(worlds=6,complete_code_reconstruction_rows=count,one_to_one_matches=matches,controls_rejected=rejected,
                assets_sha256=digests,audit_s=time.perf_counter()-st,
                scope='Independent data generation, numpy encoder/pursuit/PCA reconstruction, Hungarian transposed maximize objective and full support/rare metrics; no independent neural training')
    z.output.write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
