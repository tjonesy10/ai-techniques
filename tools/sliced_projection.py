"""X116: exact frozen vocabulary-head objective and activation gradient by row slices."""
import argparse, hashlib, json, resource, subprocess, sys, time
from pathlib import Path
import numpy as np
import torch
import torch.nn.functional as F
from safetensors import safe_open
ROOT=Path(__file__).resolve().parents[1]
SEED=20261226
def sha(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def arrhash(t):return hashlib.sha256(t.detach().contiguous().numpy().tobytes()).hexdigest()
def inputs(model,n):
    manifest=json.load((ROOT/'runs/X106-dev-001/assets.json').open())
    p=model/'model.safetensors';v=manifest[p.name];assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256']
    with safe_open(str(p),framework='pt',device='cpu') as f:w=f.get_tensor('model.embed_tokens.weight').float().contiguous()
    assert w.shape==(49152,576)
    g=torch.Generator().manual_seed(SEED)
    x=torch.randn((n,576),generator=g,dtype=torch.float32);y=torch.randint(0,49152,(n,),generator=g)
    return w,x,y
def compute(w,x,y,slice_rows):
    h=x.detach().clone().requires_grad_(True);n=len(h);rows=[];loss=0.
    st=time.perf_counter()
    for i in range(0,n,slice_rows):
        z=F.linear(h[i:i+slice_rows],w);r=F.cross_entropy(z,y[i:i+slice_rows],reduction='none')
        val=r.sum()/n
        val.backward();rows.append(r.detach().cpu());loss+=float(val.detach())
        del val,r,z
    seconds=time.perf_counter()-st
    return float(loss),torch.cat(rows),h.grad.detach(),seconds
def child(model,out,n,block):
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    t0=time.perf_counter();w,x,y=inputs(model,n);setup=time.perf_counter()-t0
    st=time.perf_counter();compute(w,x[:16],y[:16],16);warm=time.perf_counter()-st
    records=[];grads=[];losses=[]
    for _ in range(3):
        v,l,g,elapsed=compute(w,x,y,block or n);records.append({'loss':v,'seconds':elapsed,'grad_sha':arrhash(g),'row_loss_sha':arrhash(l)})
        grads.append(g.numpy().copy());losses.append(l.numpy().copy())
    result={'n':n,'block':block,'seed':SEED,'checkpoint_sha':sha(model/'model.safetensors'),'weight_sha':arrhash(w),'input_sha':arrhash(x),'target_sha':arrhash(y),'weight_bytes':w.numel()*w.element_size(),'setup_s':setup,'warm_s':warm,'runs':records,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'elapsed_s':time.perf_counter()-t0}
    out.mkdir(exist_ok=True,parents=True);name=f'{n}-{block}'
    np.savez(out/f'{name}.npz',gradient=np.stack(grads),row_loss=np.stack(losses))
    (out/f'{name}.json').write_text(json.dumps(result,indent=2)+'\n')
    print(name, result['peak_kib'],[round(x['seconds'],3) for x in records],flush=True)
def run(model,out,repeat):
    for n in ([1024] if repeat else [384,1024]):
        for blk in ([0,128] if repeat else [0,32,128]):
            subprocess.run([sys.executable,__file__,str(model),str(out),'--child',str(n),str(blk)],check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('out',type=Path);p.add_argument('--repeat',action='store_true');p.add_argument('--child',nargs=2,type=int);a=p.parse_args()
    if a.child:child(a.model,a.out,*a.child)
    else:run(a.model,a.out,a.repeat)
