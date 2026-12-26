"""Capture post-RoPE tensors and check native attention; local artifacts only."""
import argparse, hashlib, json, math, resource,time
from pathlib import Path
import numpy as np
import torch
from transformers import AutoModelForCausalLM
from tools.x143_run import verified_model
from tools.x141_run import sha

def capture(model,cases,out):
    start=time.perf_counter();torch.set_num_threads(4);torch.set_num_interop_threads(1)
    assert sha(cases)=='6629258e4ca523a2b4253ea0979db8f5a74624d5da56517ada3d011eac55b7c2'
    meta=json.loads(cases.read_text());assert verified_model(model)==meta['model_sha256']
    net=AutoModelForCausalLM.from_pretrained(model,local_files_only=True,trust_remote_code=False,use_safetensors=True,dtype=torch.float32,attn_implementation='eager').eval()
    out.mkdir(exist_ok=True,parents=True);rows=[];layers=(0,14,29)
    with torch.inference_mode():
        for length in (128,512,1024):
            cases0=[c for c in meta['cases'][str(length)] if c['kind']=='text'];assert len(cases0)==6
            for c in cases0:
                ids=torch.tensor([c['prompt']]);pref=net.model(input_ids=ids[:,:-1],use_cache=True)
                native={}
                def hook(l):
                    def f(module,args,kwargs):
                        x=kwargs.get('hidden_states',args[0] if args else None)
                        cos,sin=kwargs['position_embeddings'];q=module.q_proj(x).view(1,1,9,64).transpose(1,2)
                        # independently apply split-half rotation
                        qrot=torch.cat((-q[...,32:],q[...,:32]),dim=-1)
                        native[l]=dict(q=(q*cos.unsqueeze(1)+qrot*sin.unsqueeze(1))[0,:,0].detach().cpu().numpy().copy())
                    return f
                def out_hook(l):
                    def f(module,args):
                        native[l]['o']=args[0].reshape(1,1,9,64)[0,0].detach().cpu().numpy().copy()
                    return f
                handles=[]
                for l in layers:
                    att=net.model.layers[l].self_attn
                    handles.extend([att.register_forward_pre_hook(hook(l),with_kwargs=True),att.o_proj.register_forward_pre_hook(out_hook(l))])
                dec=net.model(input_ids=ids[:,-1:],past_key_values=pref.past_key_values,use_cache=True,output_attentions=True)
                for h in handles:h.remove()
                legacy=dec.past_key_values.to_legacy_cache();assert len(dec.attentions)==30
                for l in layers:
                    K,V=legacy[l];assert K.shape==(1,3,length,64)
                    for h in range(3):
                        qi=h*3;q=native[l]['q'][qi];k=K[0,h].detach().cpu().numpy().copy();v=V[0,h].detach().cpu().numpy().copy()
                        p=dec.attentions[l][0,qi,0].detach().cpu().numpy().copy();o=native[l]['o'][qi]
                        z=k.astype('float64')@q.astype('float64')/8.;est=np.exp(z-z.max());est/=est.sum()
                        e1=float(np.max(np.abs(est-p)));e2=float(np.max(np.abs(est@v-o)))
                        assert e1<=1e-5 and e2<=1e-4,(c['id'],length,l,h,e1,e2)
                        name=f"{length}-{c['id']}-{l}-{h}.npz";path=out/name;np.savez(path,q=q,k=k,v=v,p=p,o=o)
                        rows.append(dict(id=c['id'],length=length,layer=l,head=h,filename=name,sha256=sha(path),native_prob_max_error=e1,native_output_max_error=e2))
                del pref,dec,legacy,K,V
    assert len(rows)==162 and verified_model(model)==meta['model_sha256']
    (out/'manifest.json').write_text(json.dumps(dict(model_sha256=meta['model_sha256'],case_sha256=sha(cases),rows=rows),sort_keys=True,separators=(',',':'))+'\n')
    (out/'timing.json').write_text(json.dumps(dict(wall_s=time.perf_counter()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for a in ('model','cases','out'):p.add_argument(a,type=Path)
    a=p.parse_args();capture(a.model,a.cases,a.out)
