"""Tiny independent shared-table language model; local source, no text or weight output."""
import argparse,hashlib,json,pathlib,time,resource,math
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
import pyarrow.parquet as pq

FILES={'train.parquet':'e83889baabc497075506f91975be5fac0d45c5290b6b20582c8cd1e853d0c9f7','validation.parquet':'204929b7ff9d6184953f867dedb860e40aa69c078fc1e54b3baaa8fb28511c4c','test.parquet':'5f1bea067869d04849c0f975a2b29c4ff47d867f484f5010ea5e861eab246d91','card.md':'d5aabf145d341366745ac703b5844c442c143943b6c77929481395c822b1c28c'}
SEEDS=(101,109,127);ARMS=('separate','shared_1536','reserved768','reserved1152')
CTX=64;BATCH=8;STEPS=512;D=48;WIDTH=16;HEADS=4;LAYERS=3;VOCAB=1024
def sha(raw):return hashlib.sha256(raw).hexdigest()
def digest_model(m,include=lambda k:True):
    h=hashlib.sha256()
    for k,v in sorted(m.state_dict().items()):
        if include(k):
            h.update(k.encode());h.update(v.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()
def source(root,manifest):
    m=json.loads(manifest.read_text())
    assert m['source_hashes']==FILES and m['vocab_size']==VOCAB
    assert sha((root/'tokenizer.json').read_bytes())==m['tokenizer_sha256']
    out={}
    for split,meta in m['splits'].items():
        p=root/(split+'.npy');assert sha(p.read_bytes())==meta['file_sha256']
        x=np.load(p,allow_pickle=False);assert x.dtype==np.uint16 and len(x)==meta['tokens'] and sha(x.tobytes())==meta['sha256']
        out[split]=x
    return out
def select_keys(train,n):
    if not n:return np.array([],dtype=np.int64)
    keys=train[:-1].astype(np.int64)*VOCAB+train[1:]
    counts=np.bincount(keys,minlength=VOCAB*VOCAB)
    top=np.lexsort((np.arange(VOCAB*VOCAB),-counts))[:n]
    return np.sort(top).astype(np.int64)
def eval_starts(length,n):
    return np.random.default_rng(20261229).choice((length-1)//CTX,n,replace=False)*CTX
def collision_stats(data,starts,rows,keys):
    t=data[np.asarray(starts).reshape(-1,1)+np.arange(CTX)]
    prev=np.concatenate([np.full((len(t),1),VOCAB,dtype=np.int64),t[:,:-1]],axis=1)
    pair=prev*VOCAB+t;unique,counts=np.unique(pair,return_counts=True)
    dest=(unique//VOCAB*65537+unique%VOCAB*31337)%(rows-len(keys))+len(keys)
    if len(keys):
        i=np.minimum(np.searchsorted(keys,unique),len(keys)-1);mask=keys[i]==unique;dest[mask]=i[mask]
    occupancy=np.bincount(dest,minlength=rows);overlap=occupancy[dest]>1
    reserved=(dest<len(keys))
    return dict(observed_distinct=len(unique),occupied=int((occupancy>0).sum()),colliding_keys=int(overlap.sum()),colliding_occurrences=int(counts[overlap].sum()),occurrences=int(counts.sum()),reserved_observed=int(reserved.sum()),reserved_colliding=int((reserved&overlap).sum()))
def windows(a,starts):
    # Input and one-step-shifted next-byte labels.
    ix=np.asarray(starts)[:,None]+np.arange(CTX+1)[None,:]
    x=torch.from_numpy(a[ix].astype(np.int64))
    return x[:,:-1],x[:,1:]
class Block(nn.Module):
    def __init__(self):
        super().__init__();self.ln1=nn.LayerNorm(D);self.qkv=nn.Linear(D,3*D);self.out=nn.Linear(D,D)
        self.ln2=nn.LayerNorm(D);self.ff=nn.Sequential(nn.Linear(D,96),nn.GELU(),nn.Linear(96,D))
    def forward(self,x):
        b,t,d=x.shape
        q,k,v=self.qkv(self.ln1(x)).view(b,t,3,HEADS,D//HEADS).permute(2,0,3,1,4).unbind()
        y=F.scaled_dot_product_attention(q,k,v,is_causal=True).transpose(1,2).reshape(b,t,d)
        x=x+self.out(y);return x+self.ff(self.ln2(x))
class Model(nn.Module):
    def __init__(self,arm,keys):
        super().__init__();self.arm=arm
        self.embedding=nn.Embedding(VOCAB,D);self.position=nn.Embedding(CTX,D);self.blocks=nn.ModuleList(Block() for _ in range(LAYERS))
        self.norm=nn.LayerNorm(D);self.head=nn.Linear(D,VOCAB)
        if arm!='plain':
            self.proj=nn.ModuleList(nn.Linear(WIDTH,D,bias=False) for _ in range(LAYERS))
            self.gates=nn.ModuleList(nn.Linear(D,D) for _ in range(LAYERS))
            self.rows=1024 if arm=='separate' else 1536
            self.register_buffer('dict_keys',torch.from_numpy(keys.copy()))
            self.tables=nn.ModuleList(nn.Embedding(self.rows,WIDTH) for _ in range(LAYERS if arm in ('separate','packed') else 1))
            for table in self.tables:nn.init.normal_(table.weight,std=.1)
            if arm=='packed':self.tables=nn.ModuleList([nn.Embedding.from_pretrained(torch.cat([t.weight.detach() for t in self.tables],dim=1),freeze=False)])
    def forward(self,tokens):
        x=self.embedding(tokens)+self.position(torch.arange(tokens.shape[1]))
        if self.arm!='plain':
            previous=torch.cat([torch.full((tokens.shape[0],1),VOCAB,dtype=torch.long),tokens[:,:-1]],dim=1)
            h=(previous*65537+tokens*31337)%(self.rows-len(self.dict_keys))+len(self.dict_keys)
            if len(self.dict_keys):
                key=previous*VOCAB+tokens
                i=torch.searchsorted(self.dict_keys,key).clamp_max(len(self.dict_keys)-1)
                h=torch.where(self.dict_keys[i]==key,i,h)
            shared=self.tables[0](h) if self.arm!='separate' else None
        for j,block in enumerate(self.blocks):
            if self.arm!='plain':
                mem=self.tables[j](h) if self.arm=='separate' else shared.chunk(LAYERS,dim=-1)[j] if self.arm=='packed' else shared
                x=x+self.proj[j](mem)*torch.sigmoid(self.gates[j](x))
            x=block(x)
        return self.head(self.norm(x))
def table_digest(m):
    views=m.tables[0].weight.chunk(LAYERS,dim=-1) if m.arm=='packed' else [t.weight for t in m.tables]
    return sha(b''.join(v.detach().contiguous().numpy().tobytes() for v in views))
def bytes_tensor(t):return t.numel()*t.element_size()
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);p.add_argument('arm',choices=ARMS);p.add_argument('seed',type=int,choices=SEEDS);a=p.parse_args()
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(a.seed)
    start=time.time();d=source(a.source,a.manifest);t=time.perf_counter();keys=select_keys(d['train'],int(a.arm[8:]) if a.arm.startswith('reserved') else 0);dictionary_s=time.perf_counter()-t;m=Model(a.arm,keys)
    backbone=digest_model(m,lambda k:not k.startswith(('tables.','proj.','gates.','dict_keys')))
    initial_table=table_digest(m)
    with torch.no_grad():
        probe=torch.arange(64).reshape(1,64); p2=probe.clone();p2[:,32:]+=1
        z=m(probe);initial_probe=sha(z.contiguous().numpy().tobytes());initial_causal=float((z[:,:32]-m(p2)[:,:32]).abs().max())
    model_bytes=sum(bytes_tensor(x) for x in m.parameters())
    table_bytes=sum(bytes_tensor(x) for n,x in m.named_parameters() if n.startswith('tables.'))
    optimizer=torch.optim.AdamW(m.parameters(),lr=.003,weight_decay=.01)
    starts=np.random.default_rng(2026+a.seed).integers(0,len(d['train'])-CTX,size=(STEPS,BATCH),dtype=np.int64)
    status='complete';err=None;losses=[];t=time.perf_counter()
    try:
        for step,ss in enumerate(starts):
            if time.time()-start>110:raise TimeoutError('registered budget cutoff')
            x,y=windows(d['train'],ss);optimizer.zero_grad(set_to_none=True);z=m(x)
            loss=F.cross_entropy(z.reshape(-1,VOCAB),y.reshape(-1));assert torch.isfinite(loss)
            loss.backward();optimizer.step()
            losses.append(float(loss))
            if resource.getrusage(resource.RUSAGE_SELF).ru_maxrss>3*1024**2:raise MemoryError('registered RSS cap')
    except Exception as e:status='failed';err=f'{type(e).__name__}: {e}'
    fit_s=time.perf_counter()-t
    opt_bytes=sum(bytes_tensor(v) for state in optimizer.state.values() for v in state.values() if torch.is_tensor(v))
    result=dict(arm=a.arm,seed=a.seed,status=status,error=err,source_hashes=FILES,derived_manifest_sha256=sha(a.manifest.read_bytes()),started_at_epoch=start,bytes_lengths={s:len(x) for s,x in d.items()},initial_backbone_sha256=backbone,dictionary_s=dictionary_s,dictionary_sha256=sha(keys.tobytes()),dictionary_bytes=keys.nbytes,initial_table_sha256=initial_table,final_table_sha256=table_digest(m),initial_probe_sha256=initial_probe,initial_causal_prefix_max_delta=initial_causal,final_model_sha256=digest_model(m),parameter_bytes=model_bytes,table_bytes=table_bytes,optimizer_bytes=opt_bytes,parameter_tensors=sum(1 for _ in m.parameters()),train_steps=len(losses),train_tokens=len(losses)*CTX*BATCH,train_starts_sha256=sha(starts.tobytes()),train_losses=losses,fit_s=fit_s)
    if status=='complete':
        m.eval();t=time.perf_counter();res={}
        with torch.no_grad():
            for split,n in [('validation',64),('test',128)]:
                blocks=eval_starts(len(d[split]),n)
                rowloss=[]
                for i in range(0,n,BATCH):
                    x,y=windows(d[split],blocks[i:i+BATCH]);z=m(x)
                    per=F.cross_entropy(z.reshape(-1,VOCAB),y.reshape(-1),reduction='none').reshape(len(x),CTX)
                    rowloss.extend(float(i) for i in per.sum(dim=1))
                res[split]={'starts':blocks.tolist(),'loss_sums':rowloss,'tokens':n*CTX,'nll':sum(rowloss)/(n*CTX)}
            x,_=windows(d['test'],[0]);perturbed=x.clone();perturbed[:,32:]=(perturbed[:,32:]+1)%VOCAB
            causal=float((m(x)[:,:32]-m(perturbed)[:,:32]).abs().max())
        result.update(eval=res,causal_prefix_max_delta=causal,scoring_s=time.perf_counter()-t)
        with torch.no_grad():
            tx,_=windows(d['test'],res['test']['starts'][:64])
            for x in tx[:2]:m(x.unsqueeze(0))
            times=[]
            for x in tx:
                ti=time.perf_counter();m(x.unsqueeze(0));times.append(time.perf_counter()-ti)
        result.update(batch1_forward_s=times,batch1_median_s=float(np.median(times)))
        result['collisions']={'train':collision_stats(d['train'],starts,m.rows,keys),'test':collision_stats(d['test'],res['test']['starts'],m.rows,keys)}
    result.update(completed_at_epoch=time.time(),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+'\n')
    print(a.arm,a.seed,status,'steps',len(losses),'fit',round(fit_s,3),'nll',result.get('eval',{}).get('test',{}).get('nll'),flush=True)
if __name__=='__main__':main()
