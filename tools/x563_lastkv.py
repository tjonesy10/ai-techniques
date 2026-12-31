"""Pinned native CPU LastKV qualification; no checkpoint or remote model code."""
import hashlib
import json
import pathlib
import subprocess
import sys
import time
import types
import resource

PIN = "16481546c8b85acbe2e6f663ad0b69990330e0e4"
root = pathlib.Path(sys.argv[1]).resolve()
assert subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip() == PIN
assert not subprocess.check_output(["git", "-C", str(root), "status", "--porcelain", "--untracked-files=no"], text=True)
sys.path.insert(0, str(root))
# Avoid eager imports of unrelated multimodal model implementations.
for name in ("lastkv.models", "lastkv.ops"):
    module = types.ModuleType(name)
    module.__path__ = [str(root.joinpath(*name.split(".")))]
    sys.modules[name] = module

import torch
from lastkv.models.llm_base import FastRecurrentLastKV, RecurrentLastKVConfig, RecurrentLastKVForCausalLM

torch.set_num_threads(1)
torch.set_num_interop_threads(1)
torch.use_deterministic_algorithms(True)
assert not torch.cuda.is_available()
C, L, D, H, A = 8, 4, 16, 4, 2

# Independent token-major oracle: full lists, explicit position selection and
# ordinary softmax; same learned projections/rotary/MLP, no native cache ops.
def reference(model, tokens, full=False, window_only=False):
    keys = [[] for _ in range(L)]
    vals = [[] for _ in range(L)]
    output = []
    for t in range(tokens.shape[1]):
        h = model.model.embeddings(tokens[:, t:t+1])
        for i, layer in enumerate(model.model.layers):
            a = layer.attn
            n = layer.attn_norm(h)
            q = a.q_proj(n).reshape(-1, 1, H, D)
            k = a.k_proj(n).reshape(-1, 1, H//2, D)
            v = a.v_proj(n).reshape(-1, 1, H//2, D)
            q, k = a.rotary(q, k, seqlen_offset=t)
            keys[i].append(k)
            vals[i].append(v)
            start = max(0, t-C+1)
            idx = [(i,j) for j in range(t+1)] if full or i == A else (
                ([] if window_only else [(A,j) for j in range(start)]) +
                [(i,j) for j in range(start,t+1)])
            kk = torch.cat([keys[a][b] for a,b in idx], dim=1).repeat_interleave(2,dim=2)
            vv = torch.cat([vals[a][b] for a,b in idx], dim=1).repeat_interleave(2,dim=2)
            score = torch.einsum("bqhd,bkhd->bhqk",q,kk)/D**0.5
            att = torch.einsum("bhqk,bkhd->bqhd",score.softmax(-1),vv)
            h = h + a.o_proj(att.reshape(-1,1,H*D))
            h = h + layer.mlp(layer.mlp_norm(h))
        output.append(model.lm_head(model.model.norm(h)))
    return torch.cat(output,dim=1)

def err(a,b):
    return float((a-b).abs().max())

def schedule(n, kind):
    pattern = {"single":[1],"aligned":[8],"straddle":[3,7,2,8,1]}[kind]
    p=0
    while n:
        x=min(n,pattern[p%len(pattern)])
        yield x
        p+=1
        n-=x

def run(seed, reverse):
    torch.manual_seed(seed)
    cfg = RecurrentLastKVConfig(hidden_size=64,num_hidden_layers=L,num_heads=H,
        num_kv_heads=2,intermediate_size=128,vocab_size=128,chunk_size=C,
        v_layer_abs=A,prev_chunk_mode="sliding_1c",use_gradient_checkpointing=False)
    model = RecurrentLastKVForCausalLM(cfg)
    fast = FastRecurrentLastKV(model,use_checkpointing=False,ce_chunk_tokens=16)
    train_tokens=torch.randint(0,128,(2,24))
    opt=torch.optim.AdamW(model.parameters(),lr=.002)
    losses=[]
    for _ in range(2):
        opt.zero_grad(set_to_none=True)
        loss=fast(train_tokens,labels=train_tokens)["loss"]
        loss.backward()
        losses.append({"loss":float(loss.detach()),"finite_grads":all(
            bool(p.grad.isfinite().all()) for p in model.parameters() if p.grad is not None),
            "nonzero_grads":sum(bool(p.grad is not None and p.grad.abs().sum()>0) for p in model.parameters())})
        opt.step()
    fast.eval()
    rows=[]
    # Draw in same order; reverse execution only.
    inputs=[(n,torch.randint(0,128,(1,n))) for n in (7,8,9,15,16,17,25,65)]
    with torch.no_grad():
        for n,x in (reversed(inputs) if reverse else inputs):
            t=time.process_time(); ref=reference(model,x); ref_cpu=time.process_time()-t
            fullref=reference(model,x,full=True)
            t=time.process_time(); whole=fast(x)["logits"]; whole_cpu=time.process_time()-t
            full=fast(x,force_full_kv=True)["logits"]
            changed=x.clone(); split=max(1,n//2); changed[:,split:]=(changed[:,split:]+1)%128
            prefix=fast(changed)["logits"][:,:split]
            for kind in ("single","aligned","straddle"):
                cache=fast.init_decode_cache(1,n)
                parts=[]; pos=0; t=time.process_time()
                for step in schedule(n,kind):
                    parts.append(fast(x[:,pos:pos+step],past_key_values=cache,use_cache=True)["logits"])
                    pos+=step
                cpu=time.process_time()-t
                output=torch.cat(parts,dim=1)
                b=2*2*D*4
                actual=sum(v.untyped_storage().nbytes() for d in ("donor_k","donor_v","ring_k","ring_v") for v in getattr(cache,d).values())
                rows.append({"n":n,"schedule":kind,"whole_error":err(whole,ref),
                    "full_error":err(full,fullref),"decode_error":err(output,ref),
                    "prefix_error":err(prefix,whole[:,:split]),"cache_bytes":cache.memory_bytes(),
                    "storage_bytes":actual,"expected_bytes":b*(n+(L-1)*C),"full_bytes":b*n*L,
                    "seq_len":cache.seq_len,"reference_cpu":ref_cpu,"whole_cpu":whole_cpu,"decode_cpu":cpu,
                    "architecture_difference":err(whole,full),
                    "digest":hashlib.sha256(output.contiguous().numpy().tobytes()).hexdigest()})
        docs=[torch.randint(0,128,(1,n)) for n in (5,11,25)]
        packed=torch.cat(docs,dim=1)
        cu=torch.tensor([0,5,16,41],dtype=torch.int32)
        separate=torch.cat([fast(d)["logits"] for d in docs],dim=1)
        packed_out=fast(packed,cu_seqlens=cu)["logits"]
        altered=packed.clone(); altered[:,:5]=(altered[:,:5]+1)%128
        other=fast(altered,cu_seqlens=cu)["logits"]
        packed_check={"separate_error":err(packed_out,separate),"other_doc_error":err(other[:,5:],packed_out[:,5:])}
    return {"seed":seed,"losses":losses,"rows":rows,"packed":packed_check,
        "params":sum(p.numel() for p in model.parameters())}

if __name__=="__main__":
    import sys
    start=time.process_time()
    out={"pin":PIN,"torch":torch.__version__,"replay":sys.argv[2],"runs":[run(s,sys.argv[2]=="reverse") for s in (56301,56302,56303)]}
    out["total_cpu"]=time.process_time()-start
    out["maxrss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps(out,allow_nan=False))
