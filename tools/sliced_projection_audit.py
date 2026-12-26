"""X116 independent arithmetic, analytic per-row gradient check and receipt validation."""
import argparse,copy,hashlib,json,math,statistics,time
from pathlib import Path
import numpy as np
import torch
from safetensors import safe_open
ROOT=Path(__file__).resolve().parents[1]
def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def digest(a):return hashlib.sha256(np.ascontiguousarray(a).tobytes()).hexdigest()
def load_input(path,n):
    with safe_open(str(path/'model.safetensors'),framework='pt',device='cpu') as f:w=f.get_tensor('model.embed_tokens.weight').float().numpy()
    gen=torch.Generator().manual_seed(20261226)
    x=torch.randn(n,576,generator=gen,dtype=torch.float32).numpy();y=torch.randint(49152,(n,),generator=gen).numpy()
    return w,x,y
def check(r,a,w,x,y,n,block,analytic_loss,analytic_g,indices,checkpoint_sha):
    assert r['n']==n and r['block']==block and r['seed']==20261226
    assert r['checkpoint_sha']==checkpoint_sha and r['weight_sha']==digest(w) and r['weight_bytes']==w.nbytes
    assert r['input_sha']==digest(x) and r['target_sha']==digest(y)
    g=a['gradient'];l=a['row_loss'];assert g.shape==(3,n,576) and l.shape==(3,n)
    assert np.isfinite(g).all() and np.isfinite(l).all() and (l>=0).all()
    for i,z in enumerate(r['runs']):
        assert z['grad_sha']==digest(g[i]) and z['row_loss_sha']==digest(l[i])
        assert abs(float(l[i].astype('float64').mean())-z['loss'])<=2e-5
        assert np.max(np.abs(l[i,indices]-analytic_loss))<=2e-5
        assert np.linalg.norm(g[i,indices].astype('float64')-analytic_g)/max(np.linalg.norm(analytic_g),1e-30)<=2e-5
        assert z['seconds']>0
    assert len(r['runs'])==3 and r['peak_kib']>0
def audit(model,out):
    st=time.perf_counter();torch.set_num_threads(4);torch.set_num_interop_threads(1)
    expected=json.load((ROOT/'runs/X106-dev-001/assets.json').open())['model.safetensors']
    chk=sha(model/'model.safetensors');assert chk==expected['sha256'] and (model/'model.safetensors').stat().st_size==expected['bytes']
    result={};flags=[]
    for n in (384,1024):
        w,x,y=load_input(model,n);indices=np.array([0,n//3,2*n//3,n-1]);W=w.astype('float64')
        logits=x[indices].astype('float64')@W.T
        shifted=logits-logits.max(axis=1,keepdims=True);p=np.exp(shifted);p/=p.sum(axis=1,keepdims=True)
        analytic_loss=-np.log(p[np.arange(4),y[indices]]);p[np.arange(4),y[indices]]-=1
        analytic_g=(p@W)/n;del W,p,logits,shifted
        dense=None;dense_record=None
        for block in (0,32,128):
            name=f'{n}-{block}';r=json.load((out/f'{name}.json').open());a=np.load(out/f'{name}.npz')
            check(r,a,w,x,y,n,block,analytic_loss,analytic_g,indices,chk)
            if block==0:dense={k:a[k] for k in a.files};dense_record=r
            diff=[float(np.linalg.norm(a['gradient'][i].astype('float64')-dense['gradient'][i])/max(np.linalg.norm(dense['gradient'][i].astype('float64')),1e-30)) for i in range(3)]
            ld=[abs(r['runs'][i]['loss']-dense_record['runs'][i]['loss']) for i in range(3)]
            med=statistics.median(z['seconds'] for z in r['runs'])
            result[name]={'max_relative_gradient':max(diff),'max_loss_abs':max(ld),'peak_kib':r['peak_kib'],'median_s':med,'rss_reduction':1-r['peak_kib']/dense_record['peak_kib'],'median_ratio':med/statistics.median(z['seconds'] for z in dense_record['runs']),'receipt_sha':sha(out/f'{name}.json'),'arrays_sha':sha(out/f'{name}.npz')}
            if n==384 and block==0:
                for label in ['input','weight','loss','gradient','shape']:
                    c=copy.deepcopy(r);bad={k:a[k].copy() for k in a.files}
                    if label=='input':c['input_sha']='bad'
                    elif label=='weight':c['weight_sha']='bad'
                    elif label=='loss':c['runs'][0]['loss']+=1
                    elif label=='gradient':bad['gradient'][0,0,0]+=1
                    else:bad['gradient']=bad['gradient'][:2]
                    try:check(c,bad,w,x,y,n,block,analytic_loss,analytic_g,indices,chk)
                    except AssertionError:flags.append(label)
                    else:raise RuntimeError('accepted corruption '+label)
    primary=result['1024-128'];gate={'numerical':primary['max_loss_abs']<=2e-5 and primary['max_relative_gradient']<=2e-5,'memory':primary['rss_reduction']>=.15,'latency':primary['median_ratio']<=1.1}
    result={'configs':result,'gate':gate,'controls':flags,'gradient_rows':3*3*(384+1024),'analytic_rows':6*3*4,'audit_s':time.perf_counter()-st}
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'gate':gate,'primary':primary,'audit_s':result['audit_s']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('out',type=Path);a=p.parse_args();audit(a.model,a.out)
