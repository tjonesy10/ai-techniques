"""Matched-budget native LastKV associative recall training; X564."""
import random
import struct
from x563_lastkv import *
import torch.nn.functional as F

ARMS = ("shared", "full", "local")
SEEDS = (56401, 56402, 56403)
STEPS, BATCH = 128, 16

def make_batch(rng, n, count, offset):
    rows = []
    for i in range(count):
        slots = (0, 8, n-16, n-8)
        keys = rng.sample(range(4,8),4)
        values = rng.sample(range(16,32),4)
        row = [rng.randrange(64,128) for _ in range(n)]
        for start,k,v in zip(slots,keys,values):
            row[start:start+2] = [k,v]
        choice = (offset+i)%4
        row[-2:] = [keys[choice],values[choice]]
        rows.append(row)
    return torch.tensor(rows)

def masked_model(model, x, full=False):
    """Own layer-major baseline; native parameters, standard SDPA."""
    b,n=x.shape
    pos=torch.arange(n)
    delta=pos[:,None]-pos[None,:]
    mask=(delta>=0) & ((delta<C) if not full else torch.ones_like(delta,dtype=torch.bool))
    h=model.model.embeddings(x)
    for layer in model.model.layers:
        a=layer.attn
        z=layer.attn_norm(h)
        q=a.q_proj(z).reshape(b,n,H,D)
        k=a.k_proj(z).reshape(b,n,H//2,D)
        v=a.v_proj(z).reshape(b,n,H//2,D)
        q,k=a.rotary(q,k,seqlen_offset=0)
        att=F.scaled_dot_product_attention(q.transpose(1,2),
            k.repeat_interleave(2,dim=2).transpose(1,2),
            v.repeat_interleave(2,dim=2).transpose(1,2),attn_mask=mask)
        h=h+a.o_proj(att.transpose(1,2).reshape(b,n,H*D))
        h=h+layer.mlp(layer.mlp_norm(h))
    return model.lm_head(model.model.norm(h))

def state_hash(model):
    h=hashlib.sha256()
    for name,p in model.state_dict().items():
        h.update(name.encode()); h.update(p.detach().contiguous().numpy().tobytes())
    return h.hexdigest()

def run(seed, arm, reverse):
    torch.manual_seed(seed)
    cfg=RecurrentLastKVConfig(hidden_size=64,num_hidden_layers=L,num_heads=H,
        num_kv_heads=2,intermediate_size=128,vocab_size=128,chunk_size=C,
        v_layer_abs=A,prev_chunk_mode="sliding_1c",use_gradient_checkpointing=False)
    m=RecurrentLastKVForCausalLM(cfg)
    fast=FastRecurrentLastKV(m,use_checkpointing=False,ce_chunk_tokens=16)
    initial=state_hash(m)
    # Independent full-mask parity check, no training or heldout data.
    check=torch.arange(24).reshape(1,24)%128
    with torch.no_grad():
        parity=err(masked_model(m,check,full=True),fast(check,force_full_kv=True)["logits"])
        local_parity=err(masked_model(m,check),local_reference(m,check))
    opt=torch.optim.AdamW(m.parameters(),lr=.002)
    losses=[]
    rng=random.Random(seed)
    train_hash=hashlib.sha256()
    start=time.process_time()
    for step in range(STEPS):
        x=make_batch(rng,32,BATCH,step*BATCH)
        train_hash.update(bytes(x.flatten().tolist()))
        opt.zero_grad(set_to_none=True)
        if arm=="local":
            loss=F.cross_entropy(masked_model(m,x)[:,-2],x[:,-1])
        else:
            y=torch.full_like(x,-100); y[:,-1]=x[:,-1]
            loss=fast(x,labels=y,force_full_kv=arm=="full")["loss"]
        loss.backward()
        finite=all(bool(p.grad.isfinite().all()) for p in m.parameters() if p.grad is not None)
        losses.append([float(loss.detach()),finite])
        opt.step()
    train_cpu=time.process_time()-start
    fast.eval()
    eval_cpu=0.0; rows=[]
    rng=random.Random(seed+100000)
    panels=[(n,make_batch(rng,n,128,0)) for n in (32,64)]
    with torch.no_grad():
        for n,x in (reversed(panels) if reverse else panels):
            for batch in x.split(BATCH):
                start=time.process_time()
                a=(masked_model(m,batch[:,:-1]) if arm=="local" else
                   fast(batch[:,:-1],force_full_kv=arm=="full")["logits"])[:,-1]
                pred=a.argmax(-1)
                loss=F.cross_entropy(a,batch[:,-1],reduction="none")
                eval_cpu+=time.process_time()-start
                for line,p,l,logit in zip(batch,pred,loss,a):
                    rows.append({"tokens":bytes(line.tolist()).hex(),"prediction":int(p),
                         "nll":float(l),"logits_sha256":hashlib.sha256(logit.contiguous().numpy().tobytes()).hexdigest()})
    return {"seed":seed,"arm":arm,"initial":initial,"final":state_hash(m),
        "params":sum(p.numel() for p in m.parameters()),"train_sha256":train_hash.hexdigest(),
        "losses":losses,"full_parity":parity,"local_parity":local_parity,
        "train_cpu":train_cpu,"eval_cpu":eval_cpu,"rows":rows}

def local_reference(model,x):
    """Token-major oracle with no global donor, including at layer 2."""
    keys=[[] for _ in range(L)]; vals=[[] for _ in range(L)]; out=[]
    for t in range(x.shape[1]):
        h=model.model.embeddings(x[:,t:t+1])
        for i,layer in enumerate(model.model.layers):
            a=layer.attn; z=layer.attn_norm(h)
            q=a.q_proj(z).reshape(-1,1,H,D)
            k=a.k_proj(z).reshape(-1,1,H//2,D)
            v=a.v_proj(z).reshape(-1,1,H//2,D)
            q,k=a.rotary(q,k,seqlen_offset=t)
            keys[i].append(k); vals[i].append(v)
            kk=torch.cat(keys[i][-C:],dim=1).repeat_interleave(2,dim=2)
            vv=torch.cat(vals[i][-C:],dim=1).repeat_interleave(2,dim=2)
            score=torch.einsum("bqhd,bkhd->bhqk",q,kk)/D**.5
            att=torch.einsum("bhqk,bkhd->bqhd",score.softmax(-1),vv)
            h=h+a.o_proj(att.reshape(-1,1,H*D)); h=h+layer.mlp(layer.mlp_norm(h))
        out.append(model.lm_head(model.model.norm(h)))
    return torch.cat(out,dim=1)

if __name__=="__main__":
    arm,order=sys.argv[2:4]
    assert arm in ARMS and order in ("forward","reverse")
    start=time.process_time()
    out={"pin":PIN,"torch":torch.__version__,"arm":arm,"order":order,
         "runs":[run(seed,arm,order=="reverse") for seed in SEEDS]}
    out["cpu"]=time.process_time()-start
    out["rss_kib"]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    print(json.dumps(out,allow_nan=False))
