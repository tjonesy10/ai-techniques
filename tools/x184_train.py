"""Train matched-geometry text models and split locally learned lookup data from the backbone."""
import argparse,hashlib,json,os,pathlib,resource,time
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F
from . import x160_run as base
ROWS=16384;STEPS=128;SEEDS=(347,349);ARCHES=('shared','separate');PAGE=4096
def init(arch,keys,seed,allocate=True):
    torch.manual_seed(seed);m=base.Model('separate' if arch=='separate' else 'reserved1152',keys);m.rows=ROWS
    count=3 if arch=='separate' else 1
    m.tables=nn.ModuleList(nn.Embedding(ROWS,base.WIDTH) for _ in range(count)) if allocate else nn.ModuleList()
    for t in m.tables:nn.init.normal_(t.weight,std=.1)
    return m
def windows(length):
    v=np.arange((length-1)//64)
    for seed in (20261229,20261230,20261301,20261302,20261303):
        rem=np.random.default_rng(seed).choice(v,128,replace=False);v=np.setdiff1d(v,rem,assume_unique=True)
    assert len(v)>=48
    return np.random.default_rng(20261304).choice(v,48,replace=False)*64
def digest_file(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024**2),b''):h.update(block)
    return dict(sha256=h.hexdigest(),bytes=p.stat().st_size)
def write_pages(p,arr):
    assert arr.dtype==np.float32 and arr.shape[0]==ROWS
    stride=arr.shape[1]*4;per=PAGE//stride
    with p.open('wb') as f:
        for start in range(0,ROWS,per):
            v=arr[start:start+per].tobytes();f.write(v);f.write(bytes(PAGE-len(v)))
        f.flush();os.fsync(f.fileno())
    return dict(**digest_file(p),row_bytes=stride,rows_per_page=per,allocated_bytes=p.stat().st_blocks*512)
def main():
    p=argparse.ArgumentParser();p.add_argument('source',type=pathlib.Path);p.add_argument('manifest',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);p.add_argument('arch',choices=ARCHES);p.add_argument('seed',type=int,choices=SEEDS);a=p.parse_args()
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True)
    st=time.perf_counter();d=base.source(a.source,a.manifest);w=windows(len(d['test']));assert max(w)+64<len(d['test']);a.out.mkdir(parents=True,exist_ok=True)
    keys=base.select_keys(d['train'],1152);m=init(a.arch,keys,a.seed);initial=base.digest_model(m);initial_backbone=base.digest_model(m,lambda k:not k.startswith('tables.'))
    opt=torch.optim.AdamW(m.parameters(),lr=.003,weight_decay=.01);starts=np.random.default_rng(2026+a.seed).integers(0,len(d['train'])-64,size=(STEPS,8),dtype=np.int64);losses=[];t=time.perf_counter()
    for ss in starts:
        assert time.perf_counter()-st<120 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
        x,y=base.windows(d['train'],ss);m.zero_grad(set_to_none=True);z=m(x);loss=F.cross_entropy(z.reshape(-1,base.VOCAB),y.reshape(-1));assert torch.isfinite(loss);loss.backward();opt.step();losses.append(float(loss))
    fit=time.perf_counter()-t;backbone={k:v.detach().cpu() for k,v in m.state_dict().items() if not k.startswith('tables.')};torch.save(backbone,a.out/'backbone.pt')
    raw=[t.weight.detach().contiguous().cpu().numpy() for t in m.tables];files={}
    for i,arr in enumerate(raw):files[f'site{i}.bin']=write_pages(a.out/f'site{i}.bin',arr)
    if a.arch=='separate':files['packed.bin']=write_pages(a.out/'packed.bin',np.concatenate(raw,axis=1))
    table_bytes=sum(arr.nbytes for arr in raw);receipt=dict(arch=a.arch,seed=a.seed,source_manifest_sha256=base.sha(a.manifest.read_bytes()),dictionary_sha256=base.sha(keys.tobytes()),train_starts_sha256=base.sha(starts.tobytes()),test_starts=w.tolist(),initial_model_sha256=initial,initial_backbone_sha256=initial_backbone,final_model_sha256=base.digest_model(m),table_hashes=[base.sha(arr.tobytes()) for arr in raw],backbone_hash=base.digest_model(m,lambda k:not k.startswith('tables.')),backbone_file=digest_file(a.out/'backbone.pt'),train_losses=losses,train_steps=STEPS,train_predictions=STEPS*512,table_bytes=table_bytes,table_files=files,fit_s=fit,total_s=time.perf_counter()-st,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    (a.out/'training.json').write_text(json.dumps(receipt,indent=2)+'\n');print(a.arch,a.seed,fit,receipt['final_model_sha256'],flush=True)
if __name__=='__main__':main()
