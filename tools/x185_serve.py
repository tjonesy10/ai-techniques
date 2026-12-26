"""Exact async frequency-packed lookup, under a fixed persistent cache+map payload."""
import argparse,collections,json,pathlib,resource,time
import numpy as np
import torch
from torch.nn import functional as F
from . import x160_run as base
from . import x184_serve as prev
from . import x184_train as train
from . import x185_prepare as prep
MODES=('resident','identity','frequency','pinned');P=4096
class Store(prev.Store):
    def __init__(self,root,arch,policy):
        super().__init__(root,arch,'site-async' if arch=='shared' else 'packed-async')
        self.policy=policy;self.map=np.fromfile(root/'mapping.bin',dtype=np.uint16) if policy!='identity' else None;self.map_bytes=0 if self.map is None else self.map.nbytes
        assert self.map_bytes in (0,32768)
        self.pin={};self.capacity=64-self.map_bytes//P-(28 if policy=='pinned' else 0)
        self.prewarm=[];t=time.perf_counter_ns()
        if policy=='pinned':
            for j in range(28):
                k=(self.names[0],j);raw,st,fin=prev.fetch(self.fds[k[0]],j*P,t);self.pin[k]=raw;self.prewarm.append([list(k),st,fin,base.sha(raw)])
        self.prewarm_ns=time.perf_counter_ns()-t
    def begin(self,h,arch,t0):
        physical=h if self.map is None else torch.from_numpy(self.map[h.numpy()].astype(np.int64))
        super().begin(physical,arch,t0)
        self.cache_start+=len(self.pin);self.peak_bound+=len(self.pin)*P+self.map_bytes
    def request(self,k):
        if k in self.stage or k in self.futures:return
        if k in self.pin:
            now=time.perf_counter_ns()-self.t0;self.stage[k]=self.pin[k];self.events.append([list(k),'pinned',now,now,now])
        else:super().request(k)
    def end(self):
        issued=list(dict.fromkeys(k for g in self.req for k in g));assert len(self.stage)==len(issued)
        readset={tuple(e[0]) for e in self.events if e[1]=='read'}
        for k in issued:
            if k in readset:
                self.cache[k]=self.stage[k];self.cache.move_to_end(k)
                if len(self.cache)>self.capacity:self.cache.popitem(last=False)
        assert (len(self.cache)+len(self.pin))*P+self.map_bytes<=64*P
        return dict(events=self.events,site_times=self.wait,row_hashes=self.row_hash,cache_start=self.cache_start,cache_end=len(self.cache)+len(self.pin),unique_pages=len(issued),cache_staging_upper_bytes=self.peak_bound,reads=len(readset),submit_ns=self.submit_ns,cache_digest=base.sha(repr((list(self.pin),list(self.cache))).encode()),row_hash_ns=self.hash_ns)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);p.add_argument('checkpoint',type=pathlib.Path);p.add_argument('prepared',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);p.add_argument('policy',choices=MODES);p.add_argument('batch',type=int,choices=(1,6));p.add_argument('--reverse',action='store_true');a=p.parse_args()
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True)
    st=time.perf_counter();meta=json.loads((a.checkpoint/'training.json').read_text());pm=json.loads((a.prepared/'prepared.json').read_text());arch=meta['arch'];seed=meta['seed'];assert pm['checkpoint_sha256']==meta['final_model_sha256']
    data=base.source(a.source,a.manifest);w=prep.windows(len(data['test']));assert w.tolist()==pm['test_windows'];keys=base.select_keys(data['train'],1152);assert base.sha(keys.tobytes())==meta['dictionary_sha256']
    # Hash-check using streamed reads before creating any hot page cache.
    for name,info in meta['table_files'].items():assert train.digest_file(a.checkpoint/name)=={k:info[k] for k in ('sha256','bytes')}
    assert train.digest_file(a.prepared/'mapping.bin')==pm['mapping'] and train.digest_file(a.prepared/pm['file'])=={k:pm['file_info'][k] for k in ('sha256','bytes')}
    m=prev.load_model(a.checkpoint,arch,seed,keys,'resident' if a.policy=='resident' else 'site-async',meta);store=None if a.policy=='resident' else Store(a.checkpoint if a.policy=='identity' else a.prepared,arch,a.policy)
    setup=time.perf_counter()-st;a.out.mkdir(parents=True,exist_ok=True);rr=[];logits=np.empty((48,64,base.VOCAB),dtype=np.float32);groups=list(range(0,48,a.batch));groups=groups[::-1] if a.reverse else groups
    try:
        with torch.no_grad():
            for start in groups:
                assert time.perf_counter()-st<180 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
                x,y=base.windows(data['test'],w[start:start+a.batch]);t0=time.perf_counter_ns()
                if store:z,detail=prev.offloaded_forward(m,x,store,arch,t0)
                else:z=m(x);detail=None
                elapsed=time.perf_counter_ns()-t0
                if detail is None:detail=prev.resident_details(m,x,arch,meta);detail['row_hash_ns']=0
                else:
                    for e in detail['events']:e.append(base.sha(store.stage[tuple(e[0])]))
                v=z.numpy();logits[start:start+a.batch]=v;loss=F.cross_entropy(z.reshape(-1,base.VOCAB),y.reshape(-1),reduction='none').reshape(len(x),64).sum(dim=1)
                rr.append(dict(start=start,windows=w[start:start+a.batch].tolist(),elapsed_ns=elapsed,logits_sha256=prev.digest(v),argmax_sha256=prev.digest(v.argmax(axis=-1)),loss_sums=[float(t) for t in loss],**detail))
            x,_=base.windows(data['test'],[w[0]]);q=x.clone();q[:,32:]=(q[:,32:]+1)%base.VOCAB
            def predict(v):return prev.offloaded_forward(m,v,store,arch,time.perf_counter_ns())[0] if store else m(v)
            causal=float((predict(x)[:,:32]-predict(q)[:,:32]).abs().max())
    finally:
        if store:store.close()
    rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss;np.save(a.out/'logits.npy',logits,allow_pickle=False)
    result=dict(arch=arch,seed=seed,policy=a.policy,batch=a.batch,reverse=a.reverse,checkpoint_sha256=meta['final_model_sha256'],source_manifest_sha256=meta['source_manifest_sha256'],table_bytes=meta['table_bytes'],setup_s=setup,total_s=time.perf_counter()-st,peak_rss_kib=rss,logits_sha256=prev.digest(logits),causal_prefix_max_delta=causal,map_bytes=0 if store is None else store.map_bytes,prewarm=[] if store is None else store.prewarm,prewarm_ns=0 if not store else store.prewarm_ns,rows=rr)
    (a.out/'receipt.json').write_text(json.dumps(result,separators=(',',':'))+'\n');print(arch,seed,a.policy,a.batch,'reverse' if a.reverse else 'forward',round(np.median([r['elapsed_ns'] for r in rr])/1e6,3),'ms',sum(r['reads'] for r in rr)+len(result['prewarm']),flush=True)
if __name__=='__main__':main()
