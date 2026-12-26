"""Actual tiny text model with sparse lookup gradient and compact exact-lazy state."""
import argparse,hashlib,json,pathlib,resource,time
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from . import x160_run as base
from .x165_prepare import PIN as SHAKESPEARE
from .x171_run import update,state_for,statbytes
STEPS=256;ROWS=65536;SEEDS=(331,337);ARMS=('dense','geom','block')
LR=.003;B1=.9;B2=.999;EPS=1e-8;DECAY=1-LR*.01
B1P=B1**np.arange(STEPS+1,dtype=np.float64);B2P=B2**np.arange(STEPS+1,dtype=np.float64);DP=DECAY**np.arange(STEPS+1,dtype=np.float64)
class Lazy:
    def __init__(self,p,allocation="geom"):
        self.p=p.detach().numpy();self.R,self.W=self.p.shape
        self.map=np.full(self.R,-1,dtype=np.int32);self.n=0;self.cap=0;self.step=0
        self.m=np.empty((0,self.W),dtype=np.float32);self.v=np.empty(0,dtype=np.float32);self.last=np.empty(0,dtype=np.int32)
        self.elapsed=0.;self.lookups=None;self.allocation=allocation;self.growth_calls=0;self.growth_copy_bytes=0;self.growth_s=0.
    def grow(self,need):
        if need<=self.cap:return
        t=time.perf_counter();new=min(self.R,max(256,self.cap*2,2**int(np.ceil(np.log2(need))))) if self.allocation=="geom" else min(self.R,((need+1023)//1024)*1024)
        self.growth_calls+=1;self.growth_copy_bytes+=self.n*(self.W*4+8)
        nm=np.zeros((new,self.W),dtype=np.float32);nv=np.zeros(new,dtype=np.float32);nl=np.zeros(new,dtype=np.int32)
        nm[:self.n]=self.m[:self.n];nv[:self.n]=self.v[:self.n];nl[:self.n]=self.last[:self.n]
        self.cap=new;self.m=nm;self.v=nv;self.last=nl;self.growth_s+=time.perf_counter()-t
    def materialize(self,ids,end,allocate=True):
        ids=np.asarray(ids,dtype=np.int64)
        ix=self.map[ids];new=ids[ix<0]
        if len(new):
            assert allocate
            self.grow(self.n+len(new));ss=np.arange(self.n,self.n+len(new),dtype=np.int32);self.map[new]=ss
            self.p[new]*=DP[end];self.last[ss]=end;self.n+=len(new);ix=self.map[ids]
        for last in np.unique(self.last[ix]):
            k=end-int(last)
            if k<=0:continue
            mask=self.last[ix]==last;ii=ids[mask];ss=ix[mask];j=np.arange(1,k+1);s=last+j
            oldv=self.v[ss].astype(np.float64)
            scale=np.sum((DP[k-j]*B1P[j]/(1-B1P[s]))[None,:]/(np.sqrt(oldv[:,None]*B2P[j][None,:]/(1-B2P[s])[None,:])+EPS),axis=1)
            self.p[ii]=(DP[k]*self.p[ii].astype(np.float64)-LR*self.m[ss].astype(np.float64)*scale[:,None]).astype(np.float32)
            self.m[ss]*=B1P[k];self.v[ss]*=B2P[k];self.last[ss]=end
    def hook(self,module,args):
        begin=time.perf_counter();self.lookups=np.unique(args[0].detach().numpy());self.materialize(self.lookups,self.step);self.elapsed+=time.perf_counter()-begin
    def update(self,ids,g):
        begin=time.perf_counter();ids=np.asarray(ids,dtype=np.int64);assert np.array_equal(ids,self.lookups)
        self.step+=1;ss=self.map[ids];assert np.all(self.last[ss]==self.step-1)
        self.m[ss]=B1*self.m[ss]+(1-B1)*g;self.v[ss]=B2*self.v[ss]+(1-B2)*np.mean(g*g,axis=1)
        self.p[ids]=DECAY*self.p[ids]-LR*(self.m[ss]/(1-B1P[self.step]))/(np.sqrt(self.v[ss]/(1-B2P[self.step]))[:,None]+EPS)
        self.last[ss]=self.step;self.elapsed+=time.perf_counter()-begin
    def flush(self):
        begin=time.perf_counter();known=np.flatnonzero(self.map>=0);self.materialize(known,self.step,False);self.p[self.map<0]*=DP[self.step];self.elapsed+=time.perf_counter()-begin
        return time.perf_counter()-begin
    def bytes(self):return self.map.nbytes+self.m.nbytes+self.v.nbytes+self.last.nbytes+8
def eval_windows(length,n,corpus):
    if corpus=="shakespeare":return np.arange((length-1)//64)*64
    avail=np.arange((length-1)//64)
    for s in (20261229,20261230,20261301,20261302):
        rem=np.random.default_rng(s).choice(avail,n,replace=False);avail=np.setdiff1d(avail,rem,assume_unique=True)
    return np.random.default_rng(20261303).choice(avail,n,replace=False)*64
def probe():
    g=torch.Generator().manual_seed(303);p0=torch.rand(12,16,generator=g);p=p0.clone();q=p0.clone();dense=state_for(p,'row_adamw');lazy=Lazy(q)
    ids=[np.array(x) for x in ([0,3],[2],[0,1],[7],[0,2,3],[8],[1,9])]
    max_access=0.
    for i in ids:
        grad=torch.rand(len(i),16,generator=g)-.5;lazy.lookups=i;lazy.materialize(i,lazy.step);max_access=max(max_access,float((p[i]-q[i]).abs().max()))
        full=torch.zeros_like(p);full[i]=grad;update(p,full,dense,'row_adamw');lazy.update(i,grad.numpy());max_access=max(max_access,float((p[i]-q[i]).abs().max()))
    lazy.flush();return dict(max_access=max_access,max_final=float((p-q).abs().max()))
def main():
    p=argparse.ArgumentParser();p.add_argument('corpus',choices=('wiki','shakespeare'));p.add_argument('source',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);p.add_argument('arm',choices=ARMS);p.add_argument('seed',type=int,choices=SEEDS);a=p.parse_args()
    if a.corpus=='shakespeare':base.FILES=SHAKESPEARE
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(a.seed)
    start=time.perf_counter();d=base.source(a.source,a.manifest);
    for split,n in [("validation",64),("test",128)]:assert len(eval_windows(len(d[split]),n,a.corpus))>=n
    keys=base.select_keys(d['train'],1152);m=base.Model('reserved1152',keys);m.rows=ROWS;m.tables[0]=nn.Embedding(ROWS,base.WIDTH,sparse=a.arm!='dense');nn.init.normal_(m.tables[0].weight,std=.1)
    table=m.tables[0].weight;init=base.digest_model(m);starts=np.random.default_rng(2026+a.seed).integers(0,len(d['train'])-base.CTX,size=(STEPS,base.BATCH),dtype=np.int64)
    fit0=time.perf_counter();opt=torch.optim.AdamW([v for name,v in m.named_parameters() if not name.startswith('tables.')],lr=.003,weight_decay=.01)
    state=Lazy(table,a.arm) if a.arm!="dense" else state_for(table,'row_adamw')
    hook=m.tables[0].register_forward_pre_hook(state.hook) if a.arm!="dense" else None
    losses=[];sparse_raw=[];grad_bytes=[];unique_counts=[];accessed=set();table_s=0.
    for ss in starts:
        assert time.perf_counter()-start<85 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
        x,y=base.windows(d['train'],ss);m.zero_grad(set_to_none=True);z=m(x);loss=F.cross_entropy(z.reshape(-1,base.VOCAB),y.reshape(-1));assert torch.isfinite(loss)
        loss.backward();opt.step();begin=time.perf_counter()
        # Compute actual requested lookup set independently from gradient representation.
        prev=torch.cat([torch.full((x.shape[0],1),base.VOCAB,dtype=torch.long),x[:,:-1]],dim=1);key=prev*base.VOCAB+x;i=torch.searchsorted(m.dict_keys,key).clamp_max(len(keys)-1)
        hh=torch.where(m.dict_keys[i]==key,i,(prev*65537+x*31337)%(ROWS-len(keys))+len(keys));indices=np.unique(hh.numpy());accessed.update(map(int,indices));unique_counts.append(len(indices))
        if a.arm=='dense':
            assert not table.grad.is_sparse;grad_bytes.append(base.bytes_tensor(table.grad));sparse_raw.append(None);update(table,table.grad,state,'row_adamw')
        else:
            assert table.grad.is_sparse;raw=table.grad._indices().numel()*table.grad._indices().element_size()+table.grad._values().numel()*table.grad._values().element_size();sparse_raw.append(raw)
            g=table.grad.coalesce();grad_bytes.append(base.bytes_tensor(g.indices())+base.bytes_tensor(g.values()));assert np.array_equal(g.indices()[0].numpy(),indices)
            if a.arm!="dense":state.update(g.indices()[0].numpy(),g.values().numpy())
            else:update(table,g.to_dense(),state,'row_adamw')
        table_s+=time.perf_counter()-begin;losses.append(float(loss.detach()))
    flush_s=0.
    if a.arm!="dense":
        hook.remove();flush_s=state.flush();assert state.n==len(accessed);table_bytes=state.bytes()
        # table_s includes call to state.update; add only hook/flush time via separate elapsed measure for reporting, avoid double-counting.
        optimizer_s=state.elapsed
        state_info=dict(capacity=state.cap,active_rows=state.n,slot_map_bytes=state.map.nbytes,m_bytes=state.m.nbytes,v_bytes=state.v.nbytes,last_bytes=state.last.nbytes,growth_calls=state.growth_calls,growth_copy_bytes=state.growth_copy_bytes,growth_s=state.growth_s)
    else:
        table_bytes=statbytes(state)+8;optimizer_s=table_s;state_info=dict(capacity=ROWS,active_rows=len(accessed),slot_map_bytes=0,m_bytes=base.bytes_tensor(state['m']),v_bytes=base.bytes_tensor(state['v']),last_bytes=0)
    fit=time.perf_counter()-fit0;backbone_bytes=sum(base.bytes_tensor(v) for s in opt.state.values() for v in s.values() if torch.is_tensor(v));res=dict(corpus=a.corpus,arm=a.arm,seed=a.seed,initial_model_sha256=init,final_model_sha256=base.digest_model(m),dictionary_sha256=base.sha(keys.tobytes()),manifest_sha256=base.sha(a.manifest.read_bytes()),train_starts_sha256=base.sha(starts.tobytes()),train_steps=STEPS,train_tokens=STEPS*base.CTX*base.BATCH,train_losses=losses,unique_counts=unique_counts,unique_access=len(accessed),table_optimizer_bytes=table_bytes,whole_optimizer_bytes=table_bytes+backbone_bytes,backbone_optimizer_bytes=backbone_bytes,table_state=state_info,table_parameter_bytes=base.bytes_tensor(table),parameter_bytes=sum(base.bytes_tensor(v) for v in m.parameters()),sparse_raw_gradient_bytes=sparse_raw,gradient_bytes=grad_bytes,fit_s=fit,table_optimizer_s=optimizer_s,table_update_and_access_census_s=table_s,flush_s=flush_s,probe=probe())
    m.eval();t=time.perf_counter()
    with torch.no_grad():
        ev={}
        for split,n in [('validation',64),('test',128)]:
            ss=eval_windows(len(d[split]),n,a.corpus);n=len(ss);sums=[]
            for i in range(0,n,base.BATCH):
                x,y=base.windows(d[split],ss[i:i+base.BATCH]);z=m(x);per=F.cross_entropy(z.reshape(-1,base.VOCAB),y.reshape(-1),reduction='none').reshape(len(x),base.CTX);sums.extend(float(v) for v in per.sum(dim=1))
            ev[split]=dict(starts=ss.tolist(),loss_sums=sums,tokens=n*base.CTX,nll=sum(sums)/(n*base.CTX))
        x,_=base.windows(d['test'],[0]);q=x.clone();q[:,32:]=(q[:,32:]+1)%base.VOCAB;causal=float((m(x)[:,:32]-m(q)[:,:32]).abs().max())
    res.update(eval=ev,causal_prefix_max_delta=causal,scoring_s=time.perf_counter()-t,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,total_s=time.perf_counter()-start)
    a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps(res,indent=2)+'\n');print(a.corpus,a.arm,a.seed,round(fit,3),ev['test']['nll'],table_bytes,flush=True)
if __name__=='__main__':main()
