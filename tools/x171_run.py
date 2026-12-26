"""Matched table-only optimizer state experiment; no model or text publication."""
import argparse, hashlib, json, pathlib, resource, time, math
import numpy as np
import torch
from torch.nn import functional as F
from . import x160_run as base
from .x165_prepare import PIN as SHAKESPEARE
SEEDS=(193,197,199)
ARMS=('adamw','row_adamw','adagrad','row_adagrad')
def update(p,g,state,arm):
    """Dense update on one table, no hidden trainable state."""
    with torch.no_grad():
        if arm=='adamw' or arm=='row_adamw':
            state['step']+=1;s=state['step']
            v=g.square().mean(dim=1,keepdim=True) if arm=='row_adamw' else g.square()
            state['m'].mul_(.9).add_(g,alpha=.1)
            state['v'].mul_(.999).add_(v,alpha=.001)
            p.mul_(1-.003*.01)
            p.add_(-.003*(state['m']/(1-.9**s))/(state['v'].div(1-.999**s).sqrt()+1e-8))
        else:
            v=g.square().mean(dim=1,keepdim=True) if arm=='row_adagrad' else g.square()
            state['v'].add_(v)
            p.add_(-.01*g/(state['v'].sqrt()+1e-8))
def state_for(p,arm):
    state={'v':torch.zeros_like(p[:,:1] if arm.startswith('row_') else p)}
    if arm.endswith('adamw'):state.update(m=torch.zeros_like(p),step=0)
    return state
def statbytes(state):
    return sum(v.numel()*v.element_size() for v in state.values() if torch.is_tensor(v))
def windows(length,n):
    total=(length-1)//64;old=np.random.default_rng(20261229).choice(total,n,replace=False)
    avail=np.setdiff1d(np.arange(total),old,assume_unique=True)
    second=np.random.default_rng(20261230).choice(avail,n,replace=False)
    rest=np.setdiff1d(avail,second,assume_unique=True)
    return np.random.default_rng(20261301).choice(rest,n,replace=False)*64
def scalar_probe():
    p0=torch.tensor([[1.,-2.,3.],[.5,0.,-1.]],dtype=torch.float64)
    gs=[torch.tensor(x,dtype=torch.float64) for x in [[[1.,0.,-2.],[0.,.5,1.]],[[0.,-3.,.5],[2.,0.,0.]],[[.2,-.1,0.],[0.,0.,0.]]]]
    output={}
    for arm in ARMS:
        p=p0.clone();state=state_for(p,arm);seq=[]
        for g in gs:
            update(p,g,state,arm);seq.append(p.tolist())
        output[arm]={'sequence':seq,'state_bytes':statbytes(state)}
    return output
def main():
    p=argparse.ArgumentParser();p.add_argument('corpus',choices=('wiki','shakespeare'));p.add_argument('source',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('arm',choices=ARMS);p.add_argument('seed',type=int,choices=SEEDS);a=p.parse_args()
    if a.corpus=='shakespeare':base.FILES=SHAKESPEARE
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(a.seed)
    start=time.time();d=base.source(a.source,a.manifest);t=time.perf_counter();keys=base.select_keys(d['train'],1152);dictionary_s=time.perf_counter()-t
    m=base.Model('reserved1152',keys);table=m.tables[0].weight;state=state_for(table,a.arm)
    backbone=[v for name,v in m.named_parameters() if not name.startswith('tables.')]
    opt=torch.optim.AdamW(backbone,lr=.003,weight_decay=.01)
    init=base.digest_model(m);parameter_bytes=sum(base.bytes_tensor(v) for v in m.parameters());table_bytes=base.bytes_tensor(table)
    starts=np.random.default_rng(2026+a.seed).integers(0,len(d['train'])-base.CTX,size=(base.STEPS,base.BATCH),dtype=np.int64)
    losses=[];status='complete';err=None;t=time.perf_counter()
    try:
        for ss in starts:
            if time.time()-start>110:raise TimeoutError('registered budget cutoff')
            x,y=base.windows(d['train'],ss);m.zero_grad(set_to_none=True);z=m(x)
            loss=F.cross_entropy(z.reshape(-1,base.VOCAB),y.reshape(-1));assert torch.isfinite(loss)
            loss.backward();opt.step();update(table,table.grad,state,a.arm);losses.append(float(loss))
            if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>3*1024**2:raise MemoryError('registered RSS cap')
    except Exception as e:status='failed';err=f'{type(e).__name__}: {e}'
    fit_s=time.perf_counter()-t
    backbone_state=sum(base.bytes_tensor(v) for s in opt.state.values() for v in s.values() if torch.is_tensor(v))
    table_state=statbytes(state);shapes={k:list(v.shape) for k,v in state.items() if torch.is_tensor(v)}
    res=dict(corpus=a.corpus,arm=a.arm,seed=a.seed,status=status,error=err,source_manifest_sha256=base.sha(a.manifest.read_bytes()),started_at_epoch=start,
             initial_model_sha256=init,final_model_sha256=base.digest_model(m),dictionary_sha256=base.sha(keys.tobytes()),dictionary_bytes=keys.nbytes,
             parameter_bytes=parameter_bytes,table_bytes=table_bytes,backbone_optimizer_bytes=backbone_state,table_optimizer_bytes=table_state,optimizer_bytes=backbone_state+table_state,
             backbone_parameter_tensors=len(backbone),table_state_shapes=shapes,table_scalar_bytes=8 if 'step' in state else 0,train_steps=len(losses),train_tokens=len(losses)*base.CTX*base.BATCH,train_starts_sha256=base.sha(starts.tobytes()),train_losses=losses,
             fit_s=fit_s,dictionary_s=dictionary_s,probe=scalar_probe())
    if status=='complete':
        m.eval();t=time.perf_counter();results={}
        with torch.no_grad():
            for split,n in [('validation',64),('test',128)]:
                ss=windows(len(d[split]),n);sums=[]
                for i in range(0,n,base.BATCH):
                    x,y=base.windows(d[split],ss[i:i+base.BATCH]);z=m(x)
                    per=F.cross_entropy(z.reshape(-1,base.VOCAB),y.reshape(-1),reduction='none').reshape(len(x),base.CTX)
                    sums.extend(float(i) for i in per.sum(dim=1))
                results[split]=dict(starts=ss.tolist(),loss_sums=sums,tokens=n*base.CTX,nll=sum(sums)/(n*base.CTX))
            x,_=base.windows(d['test'],[0]);q=x.clone();q[:,32:]=(q[:,32:]+1)%base.VOCAB
            causal=float((m(x)[:,:32]-m(q)[:,:32]).abs().max())
        res.update(eval=results,causal_prefix_max_delta=causal,scoring_s=time.perf_counter()-t)
    res.update(completed_at_epoch=time.time(),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(res,indent=2)+'\n')
    print(a.corpus,a.arm,a.seed,status,'fit',round(fit_s,3),'NLL',res.get('eval',{}).get('test',{}).get('nll'),flush=True)
if __name__=='__main__':main()
