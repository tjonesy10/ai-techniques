"""Serve exact trained lookup rows from resident tensors or actual aligned direct reads."""
import argparse,collections,concurrent.futures as cf,hashlib,json,mmap,os,pathlib,resource,time
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from . import x184_train as train
from . import x160_run as base
MODES={'shared':('resident','site-sync','site-async'),'separate':('resident','site-sync','site-async','packed-sync','packed-async')}
P=4096;CAP=64
def digest(a):return base.sha(np.ascontiguousarray(a).tobytes())
def indices(tokens,keys):
    prev=torch.cat([torch.full((tokens.shape[0],1),base.VOCAB,dtype=torch.long),tokens[:,:-1]],dim=1)
    h=(prev*65537+tokens*31337)%(train.ROWS-len(keys))+len(keys)
    key=prev*base.VOCAB+tokens;i=torch.searchsorted(keys,key).clamp_max(len(keys)-1)
    return torch.where(keys[i]==key,i,h)
def page_key(row,site,packed):
    stride=192 if packed else 64;per=P//stride
    return ('packed.bin' if packed else f'site{site}.bin',int(row)//per),int(row)%per*stride+(site*64 if packed else 0)
def fetch(fd,offset,begin):
    start=time.perf_counter_ns()-begin
    with mmap.mmap(-1,P) as b:
        assert os.preadv(fd,[b],offset)==P
        raw=b[:]
    return raw,start,time.perf_counter_ns()-begin
class Store:
    def __init__(self,root,arch,mode):
        self.packed=mode.startswith('packed');self.async_=mode.endswith('async');self.names=['packed.bin'] if self.packed else [f'site{i}.bin' for i in range(1 if arch=='shared' else 3)]
        self.fds={k:os.open(root/k,os.O_RDONLY|os.O_DIRECT) for k in self.names}
        self.pool=cf.ThreadPoolExecutor(max_workers=4) if self.async_ else None;self.cache=collections.OrderedDict()
    def close(self):
        if self.pool:self.pool.shutdown()
        for fd in self.fds.values():os.close(fd)
    def begin(self,h,arch,t0):
        self.ids=h.detach().numpy();self.t0=t0;self.req=[];self.stage={};self.futures={};self.events=[];self.wait=[];self.row_hash=[];self.submit_ns=0;self.hash_ns=0
        for site in range(1 if arch=='shared' else 3):
            self.req.append(sorted(set(page_key(row,site,self.packed)[0] for row in self.ids.ravel())))
        self.cache_start=len(self.cache);self.unique=set(k for rr in self.req for k in rr)
        # For packed pages the first reader controls the deadline. Resolve cache
        # and submit direct reads once per unique page, earliest reader first.
        if self.async_:
            for group in self.req:
                for k in group:self.request(k)
            self.submit_ns=time.perf_counter_ns()-self.t0
        self.peak_bound=(self.cache_start+len(self.unique)+(4 if self.async_ else 1))*P+self.ids.size*64
    def request(self,k):
        if k in self.stage or k in self.futures:return
        now=time.perf_counter_ns()-self.t0
        if k in self.cache:
            raw=self.cache[k];self.cache.move_to_end(k);self.stage[k]=raw
            self.events.append([list(k),'hit',now,now,now])
        elif self.async_:
            self.futures[k]=(now,self.pool.submit(fetch,self.fds[k[0]],k[1]*P,self.t0))
        else:
            raw,t1,t2=fetch(self.fds[k[0]],k[1]*P,self.t0);self.stage[k]=raw
            self.events.append([list(k),'read',now,t1,t2])
            # Admit after finishing all sites, identical logical issue-order discipline.
    def site(self,site):
        t0=time.perf_counter_ns()-self.t0
        for k in self.req[site]:
            self.request(k)
            if k not in self.stage:
                submit,f=self.futures[k];raw,t1,t2=f.result();self.stage[k]=raw
                self.events.append([list(k),'read',submit,t1,t2])
        t1=time.perf_counter_ns()-self.t0
        # Use independent contiguous gathering, not a view of entire disk tables.
        out=np.empty((*self.ids.shape,16),dtype=np.float32)
        for pos,row in np.ndenumerate(self.ids):
            k,off=page_key(row,site,self.packed);out[pos]=np.frombuffer(self.stage[k],dtype=np.float32,count=16,offset=off)
        t2=time.perf_counter_ns()-self.t0
        self.wait.append([site,t0,t1,t2]);a=time.perf_counter_ns();self.row_hash.append(digest(out));self.hash_ns+=time.perf_counter_ns()-a;return torch.from_numpy(out)
    def end(self):
        # Read-only per-step staging and deterministic admission in logical
        # earliest-reader order, not variable completion order.
        issued=list(dict.fromkeys(k for g in self.req for k in g));assert len(self.stage)==len(issued)
        readset={tuple(e[0]) for e in self.events if e[1]=='read'}
        for k in issued:
            if k in readset:
                self.cache[k]=self.stage[k];self.cache.move_to_end(k)
                if len(self.cache)>CAP:self.cache.popitem(last=False)
        return dict(events=self.events,site_times=self.wait,row_hashes=self.row_hash,cache_start=self.cache_start,cache_end=len(self.cache),unique_pages=len(issued),cache_staging_upper_bytes=self.peak_bound,reads=len(readset),submit_ns=self.submit_ns,cache_digest=base.sha(repr(list(self.cache)).encode()),row_hash_ns=self.hash_ns)
def load_model(root,arch,seed,keys,mode,meta):
    resident=mode=='resident';m=train.init(arch,keys,seed,allocate=resident)
    assert train.digest_file(root/'backbone.pt')==meta['backbone_file']
    backbone=torch.load(root/'backbone.pt',weights_only=True,map_location='cpu')
    missing,unexpected=m.load_state_dict(backbone,strict=False)
    assert not unexpected and set(missing)==({f'tables.{i}.weight' for i in range(len(m.tables))} if resident else set())
    assert base.digest_model(m,lambda k:not k.startswith('tables.'))==meta['backbone_hash']
    if resident:
        with torch.no_grad():
            for i,t in enumerate(m.tables):
                # 64-byte site records divide a page exactly.
                a=np.fromfile(root/f'site{i}.bin',dtype=np.float32).reshape(train.ROWS,16)
                assert digest(a)==meta['table_hashes'][i];t.weight.copy_(torch.from_numpy(a))
        assert base.digest_model(m)==meta['final_model_sha256']
    return m.eval()
def offloaded_forward(m,tokens,store,arch,t0):
    h=indices(tokens,m.dict_keys);store.begin(h,arch,t0)
    x=m.embedding(tokens)+m.position(torch.arange(tokens.shape[1]));shared=store.site(0) if arch=='shared' else None
    for i,block in enumerate(m.blocks):
        mem=store.site(i) if arch=='separate' else shared
        x=x+m.proj[i](mem)*torch.sigmoid(m.gates[i](x));x=block(x)
        # Release separate site output before next site gathering.
        del mem
    result=m.head(m.norm(x));details=store.end();details['indices_sha256']=digest(h.numpy())
    return result,details
def resident_details(m,tokens,arch,meta):
    h=indices(tokens,m.dict_keys);hs=[digest(t(h).detach().numpy()) for t in m.tables];return dict(indices_sha256=digest(h.numpy()),row_hashes=hs,events=[],site_times=[],cache_start=0,cache_end=0,unique_pages=0,cache_staging_upper_bytes=meta['table_bytes'],reads=0,submit_ns=0,cache_digest=None)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);p.add_argument('checkpoint',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);p.add_argument('mode');p.add_argument('batch',type=int,choices=(1,6));p.add_argument('--reverse',action='store_true');a=p.parse_args()
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True)
    st=time.perf_counter();meta=json.loads((a.checkpoint/'training.json').read_text());arch=meta['arch'];seed=meta['seed'];assert a.mode in MODES[arch]
    d=base.source(a.source,a.manifest);w=train.windows(len(d['test']));assert w.tolist()==meta['test_starts'];keys=base.select_keys(d['train'],1152);assert digest(keys)==meta['dictionary_sha256']
    # Hash-check all exported files before timed inference, not loading any
    # entire table in an offloaded process. Stream one MiB at a time.
    for name,info in meta['table_files'].items():
        assert train.digest_file(a.checkpoint/name)=={k:info[k] for k in ('sha256','bytes')}
    m=load_model(a.checkpoint,arch,seed,keys,a.mode,meta);store=None if a.mode=='resident' else Store(a.checkpoint,arch,a.mode)
    a.out.mkdir(parents=True,exist_ok=True);setup=time.perf_counter()-st;rr=[];logits=np.empty((48,64,base.VOCAB),dtype=np.float32)
    groups=list(range(0,48,a.batch));groups=groups[::-1] if a.reverse else groups
    try:
        with torch.no_grad():
            for start in groups:
                assert time.perf_counter()-st<180 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
                x,y=base.windows(d['test'],w[start:start+a.batch]);t0=time.perf_counter_ns()
                if store:z,detail=offloaded_forward(m,x,store,arch,t0)
                else:z=m(x);detail=None
                elapsed=time.perf_counter_ns()-t0
                if detail is None:detail=resident_details(m,x,arch,meta);detail["row_hash_ns"]=0
                else:
                    # Page digest instrumentation outside timed forward, using the exact bytes served.
                    for e in detail["events"]:e.append(base.sha(store.stage[tuple(e[0])]))
                v=z.numpy();logits[start:start+a.batch]=v
                losses=F.cross_entropy(z.reshape(-1,base.VOCAB),y.reshape(-1),reduction='none').reshape(len(x),64).sum(dim=1)
                rr.append(dict(start=start,windows=w[start:start+a.batch].tolist(),elapsed_ns=elapsed,logits_sha256=digest(v),argmax_sha256=digest(v.argmax(axis=-1)),loss_sums=[float(t) for t in losses],**detail))
            # Separate causal prefix check excluded from timed score and counters.
            x,_=base.windows(d['test'],[w[0]]);q=x.clone();q[:,32:]=(q[:,32:]+1)%base.VOCAB
            def predict(v):return offloaded_forward(m,v,store,arch,time.perf_counter_ns())[0] if store else m(v)
            causal=float((predict(x)[:,:32]-predict(q)[:,:32]).abs().max())
    finally:
        if store:store.close()
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    np.save(a.out/'logits.npy',logits,allow_pickle=False)
    result=dict(arch=arch,seed=seed,mode=a.mode,batch=a.batch,reverse=a.reverse,checkpoint_sha256=meta['final_model_sha256'],source_manifest_sha256=meta['source_manifest_sha256'],table_bytes=meta['table_bytes'],setup_s=setup,total_s=time.perf_counter()-st,peak_rss_kib=rss,logits_sha256=digest(logits),causal_prefix_max_delta=causal,rows=rr)
    (a.out/'receipt.json').write_text(json.dumps(result,separators=(',',':'))+'\n')
    print(arch,seed,a.mode,a.batch,'reverse' if a.reverse else 'forward',round(np.median([r['elapsed_ns'] for r in rr])/1e6,3),'ms',sum(r['reads'] for r in rr),flush=True)
if __name__=='__main__':main()
