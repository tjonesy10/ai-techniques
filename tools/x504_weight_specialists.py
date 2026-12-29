"""Physically narrow frozen Llama SwiGLU channels; compare necessity and sufficiency."""
import argparse,contextlib,hashlib,json,math,os,resource,time
from pathlib import Path
import numpy as np
import torch
from torch import nn
from transformers import AutoModelForCausalLM

NTHREAD=4
torch.set_num_threads(NTHREAD)
torch.set_num_interop_threads(1)
torch.manual_seed(504)
def sha(p):return hashlib.file_digest(p.open("rb"),"sha256").hexdigest()
def slices(rows,n=16):
    return [rows[i:i+n] for i in range(0,len(rows),n)]
def batch(rows):
    lens=[len(r["input_ids"]) for r in rows]; L=max(lens)
    ids=torch.tensor([r["input_ids"]+[2]*(L-l) for r,l in zip(rows,lens)],dtype=torch.long)
    mask=torch.arange(L)[None,:]<torch.tensor(lens)[:,None]
    return ids,mask,torch.tensor(lens)-1
def logits(m,rows,callback=None):
    ret=[]
    for rr in slices(rows):
        ids,mask,last=batch(rr)
        if callback:callback(mask)
        h=m.model(input_ids=ids,attention_mask=mask,use_cache=False,return_dict=True).last_hidden_state
        z=h[torch.arange(len(rr)),last]
        for i,r in enumerate(rr):
            c=torch.tensor(r["candidate_ids"],dtype=torch.long)
            score=(m.lm_head.weight[c]@z[i]).tolist()
            ret.append({"id":r["id"],"scores":score,"prediction":r["candidate_ids"][max(range(len(score)),key=lambda j:score[j])]})
    return ret
def official_check(m,rows):
    ids,mask,last=batch(rows)
    y=m(input_ids=ids,attention_mask=mask,use_cache=False).logits
    p=logits(m,rows)
    err=max(abs(v-float(y[i,last[i],cid])) for i,(r,result) in enumerate(zip(rows,p)) for cid,v in zip(r["candidate_ids"],result["scores"]))
    if err>2e-4:raise ValueError("restricted projection mismatch "+str(err))
    return err
def scores(rows,pred):
    d={}
    for r,p in zip(rows,pred):
        if r["id"]!=p["id"]:raise ValueError("row mismatch")
        key=r["domain"]+"/"+r["variant"];kind="kind/"+r["kind"]+"/"+r["variant"]
        for k in [key,kind]:
            n,c=d.get(k,[0,0]);d[k]=[n+1,c+int(p["prediction"]==r["gold"])]
    return d
def profile(m,rows):
    mlps=[l.mlp for l in m.model.layers]
    stats=[torch.zeros(x.down_proj.in_features,dtype=torch.float64) for x in mlps]
    valid=[None];total=[0]
    def cb(mask):
        valid[0]=mask;total[0]+=int(mask.sum())
    def hook(i):
        def record(mod,args):
            h=args[0][valid[0]]
            stats[i].add_(h.abs().sum(dim=0).double())
        return record
    handles=[mlp.down_proj.register_forward_pre_hook(hook(i)) for i,mlp in enumerate(mlps)]
    try:p=logits(m,rows,cb)
    finally:
        for h in handles:h.remove()
    return p,[s.numpy()/total[0] for s in stats]
def masks(m,sal):
    out={k:[] for k in ["math","fact","rand-math","rand-fact"]}
    norms=[]
    rng=np.random.default_rng(504)
    for i,l in enumerate(m.model.layers):
        norm=torch.linalg.vector_norm(l.mlp.down_proj.weight,dim=0).numpy()
        # Contribution proxy uses down-output norm. Relative domain enrichment.
        a=sal["math"][i]*norm;b=sal["fact"][i]*norm
        a/=max(1e-30,a.mean());b/=max(1e-30,b.mean())
        enrich=np.log(a+1e-8)-np.log(b+1e-8)
        order=np.argsort(enrich,kind="stable");n=len(order)//4
        math_idx=np.sort(order[-n:]);fact_idx=np.sort(order[:n])
        bins=np.array_split(np.argsort(norm,kind="stable"),8)
        def matched(target):
            chosen=[]
            for ids in bins:
                count=len(np.intersect1d(ids,target))
                chosen.extend(rng.choice(ids,size=count,replace=False).tolist())
            return np.array(sorted(chosen))
        rm=matched(math_idx);rf=matched(fact_idx)
        for k,v in zip(out,(math_idx,fact_idx,rm,rf)):out[k].append(v.tolist())
        norms.append({"layer":i,"math_norm":float(np.linalg.norm(norm[math_idx])),"rand_math_norm":float(np.linalg.norm(norm[rm])),
                      "fact_norm":float(np.linalg.norm(norm[fact_idx])),"rand_fact_norm":float(np.linalg.norm(norm[rf]))})
    return out,norms
class Narrow(nn.Module):
    def __init__(self,base,idx):
        super().__init__()
        self.gate=nn.Linear(base.gate_proj.in_features,len(idx),bias=False)
        self.up=nn.Linear(base.up_proj.in_features,len(idx),bias=False)
        self.down=nn.Linear(len(idx),base.down_proj.out_features,bias=False)
        with torch.no_grad():
            self.gate.weight.copy_(base.gate_proj.weight[idx])
            self.up.weight.copy_(base.up_proj.weight[idx])
            self.down.weight.copy_(base.down_proj.weight[:,idx])
    def forward(self,x):
        return self.down(torch.nn.functional.silu(self.gate(x))*self.up(x))
@contextlib.contextmanager
def narrowed(m,keep):
    old=[l.mlp for l in m.model.layers]
    try:
        for l,o,k in zip(m.model.layers,old,keep):l.mlp=Narrow(o,k).eval()
        yield
    finally:
        for l,o in zip(m.model.layers,old):l.mlp=o
@contextlib.contextmanager
def dense_mask(m,keep):
    handles=[]
    for l,k in zip(m.model.layers,keep):
        bit=torch.zeros(l.mlp.down_proj.in_features);bit[k]=1
        handles.append(l.mlp.down_proj.register_forward_pre_hook(lambda _,a,bit=bit:(a[0]*bit,)))
    try:yield
    finally:
        for h in handles:h.remove()
def maximum_diff(a,b):
    return max(abs(x-y) for p,q in zip(a,b) for x,y in zip(p["scores"],q["scores"]))
def nparams(m):return sum(p.numel() for p in m.parameters())
def model_digest(m):
    h=hashlib.sha256()
    for k,v in m.state_dict().items():
        h.update(k.encode());h.update(v.detach().contiguous().numpy().tobytes())
    return h.hexdigest()
def write(path,data):path.write_text(json.dumps(data,separators=(",",":"),allow_nan=False)+"\n")

@torch.inference_mode()
def run(model_dir,cases_path,out,assets):
    out.mkdir(parents=True,exist_ok=True)
    for name in ["config.json","model.safetensors","tokenizer.json","tokenizer_config.json"]:
        if sha(model_dir/name)!=assets[name]["sha256"] or (model_dir/name).stat().st_size!=assets[name]["bytes"]:raise ValueError("asset mismatch")
    rows=json.loads(cases_path.read_text())
    dev={d:[r for r in rows if r["split"]=="dev" and r["domain"]==d] for d in ("math","fact")}
    held=[r for r in rows if r["split"]=="heldout"]
    t=time.process_time()
    m=AutoModelForCausalLM.from_pretrained(model_dir,local_files_only=True,trust_remote_code=False,
        torch_dtype=torch.float32,attn_implementation="eager").eval()
    load_cpu=time.process_time()-t
    frozen=model_digest(m); full_params=nparams(m)
    check=official_check(m,held[:2])
    t=time.process_time()
    sal={};dev_pred={}
    for d in ("math","fact"):
        dev_pred[d],sal[d]=profile(m,dev[d])
    dev_metrics={d:scores(dev[d],dev_pred[d]) for d in dev}
    baseline=logits(m,held[:2])
    masks_,norms=masks(m,sal)
    sal_cpu=time.process_time()-t
    write(out/"mask-freeze.json",{"masks":masks_,"matched_norms":norms,"frozen_model_digest":frozen,
          "dev_metrics":dev_metrics,"source_cases_sha256":sha(cases_path),"official_projection_error":check,
          "full_params":full_params,"load_cpu":load_cpu,"dev_profile_and_mask_cpu":sal_cpu})
    # No held-out gold access by mask construction; rows are predeclared independent fixtures.
    def timed():
        logits(m,held[:2])
        t=time.process_time();p=logits(m,held);return p,time.process_time()-t
    base,bcpu=timed()
    results={"full":{"predictions":base,"cpu_s":bcpu,"params":full_params}}
    base_scores=scores(held,base)
    if any(base_scores[d+"/clean"][1]<math.ceil(.60*48) for d in ("math","fact")):
        write(out/"results.json",{"admitted":False,"arms":results,"base_scores":base_scores,"restored":model_digest(m)==frozen,
              "reason":"base competence gate <60% on at least one clean held-out domain","peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})
        return
    width=m.model.layers[0].mlp.down_proj.in_features
    for intervention in ("lesion","keep"):
        for k,idx in masks_.items():
            keep=[v if intervention=="keep" else sorted(set(range(width))-set(v)) for v in idx]
            # Dense masked mathematical reference on a small mixed-domain control batch.
            controls=[held[0], next(r for r in held if r["domain"]=="math")]
            with dense_mask(m,keep):ref=logits(m,controls)
            t=time.process_time()
            with narrowed(m,keep):
                construction=time.process_time()-t
                compact=logits(m,controls)
                err=maximum_diff(ref,compact)
                if err>5e-4:raise ValueError(f"compaction mismatch {intervention}/{k}: {err}")
                p,cpu=timed();params=nparams(m)
            restored=maximum_diff(baseline,logits(m,held[:2]))
            if restored>1e-6:raise ValueError("restoration mismatch")
            results[intervention+"/"+k]={"predictions":p,"cpu_s":cpu,"params":params,
                   "build_cpu_s":construction,"reference_error":err,"restored_error":restored}
            print(intervention,k,scores(held,p),cpu,flush=True)
    end_digest=model_digest(m)
    write(out/"results.json",{"admitted":True,"arms":results,"base_scores":base_scores,"restored":end_digest==frozen,
            "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss})

if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("model",type=Path);ap.add_argument("cases",type=Path);ap.add_argument("out",type=Path)
    ap.add_argument("--assets",type=Path,default=Path("runs/X106-dev-001/assets.json"));a=ap.parse_args()
    run(a.model,a.cases,a.out,json.loads(a.assets.read_text()))
