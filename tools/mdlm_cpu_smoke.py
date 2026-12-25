"""Strict offline smoke of the publisher's FP32 MDLM with a small CPU portability patch.
No checkpoint pickle, no remote imports, no generation quality claims.
"""
import argparse, hashlib, importlib, json, os, resource, shutil, sys, time
from pathlib import Path
from prepare_arloop_assets import verify

def verified_assets(root,manifest):
    for name,m in manifest["models"].items():
        for f,meta in m["files"].items():
            if not verify(root/name/f,meta):raise ValueError(f"unverified asset {name}/{f}")

def adapt(source):
    # All replacements are anchored against the hash-pinned publisher file.
    def replace(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError("patch anchor mismatch: "+old)
        source=source.replace(old,new)
    replace("import einops\nimport flash_attn\nimport flash_attn.layers.rotary\nimport huggingface_hub\nimport omegaconf\n","")
    replace("torch._C._jit_set_profiling_mode(False)\ntorch._C._jit_set_profiling_executor(False)\ntorch._C._jit_override_can_fuse_on_cpu(True)\ntorch._C._jit_override_can_fuse_on_gpu(True)\n","")
    source=source.replace("@torch.jit.script\n","")
    # TorchScript captured the original elementwise modulate function when
    # compiled. Removing its decorator changes late binding: a second
    # modulate definition later unsqueezes, producing an extra dimension.
    replace("  return modulate(x, shift, scale)\n","  return x * (1 + scale) + shift\n")
    replace("  cos = cos[0,:,0,0,:cos.shape[-1]//2]\n  sin = sin[0,:,0,0,:sin.shape[-1]//2]\n  return flash_attn.layers.rotary.apply_rotary_emb_qkv_(qkv, cos, sin)","  return qkv * cos + rotate_half(qkv) * sin")
    replace("  return einops.rearrange(attention_output,\n                          'b s h d -> b s (h d)')","  return attention_output.reshape(batch_size, seq_len, num_heads * head_dim)")
    replace("    qkv = einops.rearrange(\n      qkv,\n      'b s (three h d) -> b s three h d',\n      three=3,\n      h=self.n_heads)","    qkv = qkv.reshape(batch_size, seq_len, 3, self.n_heads, -1)")
    source=source.replace("torch.cuda.amp.autocast(enabled=False)","torch.autocast(device_type='cpu', enabled=False)").replace("torch.cuda.amp.autocast(dtype=self.precision)","torch.autocast(device_type='cpu', enabled=False)")
    return source

def main():
    p=argparse.ArgumentParser();p.add_argument("--root",type=Path,required=True);p.add_argument("--manifest",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    os.environ.update(HF_HUB_OFFLINE="1",TRANSFORMERS_OFFLINE="1",CUDA_VISIBLE_DEVICES="")
    manifest=json.loads(a.manifest.read_text());verified_assets(a.root,manifest)
    import torch,transformers,safetensors,tokenizers
    from safetensors.torch import load_file
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.manual_seed(48)
    assert not torch.cuda.is_available()
    root=a.root/"mdlm";a.out.mkdir(parents=True,exist_ok=True)
    pkg=a.out/"mdlm_cpu_package";pkg.mkdir(exist_ok=True);(pkg/"__init__.py").write_text("")
    shutil.copyfile(root/"configuration_mdlm.py",pkg/"configuration_mdlm.py")
    patched=adapt((root/"modeling_mdlm_2.py").read_text());(pkg/"modeling_mdlm_2.py").write_text(patched)
    sys.path.insert(0,str(a.out.resolve()))
    mod=importlib.import_module("mdlm_cpu_package.modeling_mdlm_2")
    # Explicitly check the original JIT-captured modulation broadcast.
    x=torch.randn(2,5,8);shift=torch.randn(2,1,8);scale=torch.randn(2,1,8)
    modulated=mod.modulate_fused(x,shift,scale)
    assert modulated.shape==x.shape and torch.equal(modulated,x*(1+scale)+shift)
    # Independent complex-plane expression for the non-interleaved Q/K rotation.
    qkv=torch.randn(2,5,3,3,8);rot=mod.Rotary(8);cos,sin=rot(qkv)
    got=mod.apply_rotary_pos_emb(qkv,cos,sin)
    qk=qkv[:,:,:2];z=torch.complex(qk[...,:4],qk[...,4:])
    theta=torch.outer(torch.arange(5,dtype=torch.float32),rot.inv_freq)[None,:,None,None,:]
    ref=z*torch.polar(torch.ones_like(theta),theta)
    reference=torch.cat([torch.cat([ref.real,ref.imag],-1),qkv[:,:,2:]],dim=2)
    rotary_error=(got-reference).abs().max().item();assert rotary_error<1e-6
    assert torch.equal(got[:,:,2],qkv[:,:,2])
    started=time.perf_counter()
    cfg=mod.MDLMConfig(**json.loads((root/"config.json").read_text()))
    model=mod.DITBackbone(cfg).eval()
    weights=load_file(str(root/"model.safetensors"),device="cpu")
    assert all(k.startswith("backbone.") for k in weights)
    model.load_state_dict({k.removeprefix("backbone."):v for k,v in weights.items()},strict=True);del weights
    params=sum(v.numel() for v in model.parameters());load_s=time.perf_counter()-started
    tokenizer=tokenizers.Tokenizer.from_file(str(a.root/"gpt2"/"tokenizer.json"))
    assert tokenizer.get_vocab_size()==50257 and cfg.vocab_size==50258
    cases=[]
    with torch.inference_mode():
        for text in ("The capital of France is Paris.","A cat sat on the mat beside the window."):
            ids=tokenizer.encode(text).ids;original=torch.tensor([ids])
            masked=original.clone();masked[0,1::2]=50257
            sigma=torch.zeros(1)
            t=time.perf_counter();logits,_=model(masked,sigma);elapsed=time.perf_counter()-t
            assert list(logits.shape)==[1,len(ids),50258] and torch.isfinite(logits).all()
            # Compare the time-disabled checkpoint at two different sigma inputs.
            other,_=model(masked,torch.ones(1));delta=(other-logits).abs().max().item();assert delta<=1e-6
            cases.append(dict(input_tokens=len(ids),mask_positions=(masked[0]==50257).nonzero().flatten().tolist(),shape=list(logits.shape),elapsed_seconds=elapsed,sigma_invariance_max=delta,finite=True))
    data=dict(parameters=params,strict_state_load=True,rotary_reference_max_abs_error=rotary_error,value_identity=True,cases=cases,load_seconds=load_s,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,device="CPU",threads=4,precision="FP32",torch=torch.__version__,transformers=transformers.__version__,safetensors=safetensors.__version__,tokenizers=tokenizers.__version__,patched_source_sha256=hashlib.sha256(patched.encode()).hexdigest(),wall_power_w=None,total_energy_j=None)
    (a.out/"report.json").write_text(json.dumps(data,indent=2)+"\n");print(json.dumps(data,indent=2))
if __name__=="__main__":main()
