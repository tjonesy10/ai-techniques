"""X115: independent rank-one ephemeral adaptation + selected exact token memory."""
import argparse, hashlib, json, math, resource, time, struct
from pathlib import Path
import torch
from torch import nn
import torch.nn.functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer
try:
    from tools.longmemeval_compact_reader import select as select114, manifest
    from tools.longmemeval_evidence_retrieval import sha, SOURCE_HASH
except ModuleNotFoundError:
    from longmemeval_compact_reader import select as select114, manifest
    from longmemeval_evidence_retrieval import sha, SOURCE_HASH
SEED=20261226
ARMS=('zero','full','recent2048','selected2048','selected512','adapter','hybrid')
def digest(s):return hashlib.sha256(s.encode()).hexdigest()
def tokenhash(a): return hashlib.sha256(struct.pack('<'+'H'*len(a),*a)).hexdigest()
def select(src,tok):
    assert sha(src)==SOURCE_HASH and src.stat().st_size==277383467
    x114,_=select114(src);excluded={r['question_id'] for r in x114};del x114
    data=json.load(src.open())
    for ty in ('knowledge-update','temporal-reasoning','multi-session'):
        rows=sorted((r for r in data if r['question_type']==ty and not r['question_id'].endswith('_abs')),key=lambda r:(digest('X113:'+r['question_id']),r['question_id']))
        excluded.update(r['question_id'] for r in rows[:6])
    rows=sorted((r for r in data if r['question_id'] not in excluded and not r['question_id'].endswith('_abs')),key=lambda r:(digest('X115:'+r['question_id']),r['question_id']))
    cases=[]
    for row in rows:
        seen=set();sessions=[]
        for i,(sid,date,session) in enumerate(zip(row['haystack_session_ids'],row['haystack_dates'],row['haystack_sessions'],strict=True)):
            if sid in seen:continue
            seen.add(sid);sessions.append((date,i,session))
        text='\n'.join(t['role']+': '+t['content'] for _,_,s in sorted(sessions,key=lambda x:x[:2]) for t in s if t['role'] in ('user','assistant'))
        ids=tok.encode(text,add_special_tokens=False,verbose=False)
        if len(ids)<3200:continue
        cases.append((row['question_id'],ids[-3200:-128],ids[-128:]))
        if len(cases)==6:break
    assert len(cases)==6
    return cases
def weight_hash(model):
    h=hashlib.sha256()
    for n,p in model.named_parameters():
        h.update(n.encode());h.update(p.detach().numpy().tobytes())
    return h.hexdigest()
class RankOne(nn.Module):
    def __init__(self,base):
        super().__init__();self.base=base
        assert base.in_features==576 and base.out_features==192
        torch.manual_seed(SEED)
        self.a=nn.Parameter(torch.randn(576,dtype=torch.float32)*.02);self.b=nn.Parameter(torch.zeros(192,dtype=torch.float32))
    def forward(self,x):return self.base(x)+(x@self.a).unsqueeze(-1)*self.b
    def norm(self):return float((self.a.norm()*self.b.norm()).detach())
    @torch.no_grad()
    def clamp(self):
        n=self.norm()
        if n>.15:self.b.mul_(.15/n)
def targets_nll(model,hidden,target,block=32):
    values=[]
    for i in range(0,len(target),block):
        logits=model.lm_head(hidden[:,i:i+block,:]).float()
        nll=-F.log_softmax(logits,dim=-1).gather(-1,target[None,i:i+block,None]).view(-1)
        values.extend(nll.cpu().tolist())
    assert all(math.isfinite(x) and x>=0 for x in values)
    return values
@torch.inference_mode()
def salience(model,prefix):
    scores=[]
    for i in range(0,len(prefix),384):
        t=torch.tensor([prefix[i:i+384]])
        h=model.model(input_ids=t,use_cache=False).last_hidden_state
        nll=targets_nll(model,h[:,:-1,:],t[0,1:])
        for j in range(0,384,64):
            local=nll[max(0,j-1):j+63]
            scores.append(sum(local)/len(local))
    assert len(scores)==48
    return scores
def use_blocks(prefix,ordinals):
    return [t for i in sorted(ordinals) for t in prefix[i*64:(i+1)*64]]
def cache_bytes(cache):
    if cache is None:return 0
    kv=cache.to_legacy_cache() if hasattr(cache,'to_legacy_cache') else cache
    return sum(t.numel()*t.element_size() for layer in kv for t in layer if isinstance(t,torch.Tensor))
@torch.inference_mode()
def evaluate(model,prefix,cont):
    past=None; t=time.perf_counter()
    if prefix:
        out=model.model(input_ids=torch.tensor([prefix]),use_cache=True)
        past=out.past_key_values;del out
    prefill=time.perf_counter()-t;stored=cache_bytes(past)
    t=time.perf_counter();x=torch.tensor([cont])
    h=model.model(input_ids=x,past_key_values=past,use_cache=False).last_hidden_state
    nll=targets_nll(model,h[:,:-1,:],x[0,1:]);score=time.perf_counter()-t
    return {'nll':nll,'prefill_s':prefill,'score_s':score,'cache_bytes':stored,'mean_nll':sum(nll)/len(nll),'prefix_length':len(prefix)}
def adapt(model,prefix):
    attention=model.model.layers[-1].self_attn
    base=attention.v_proj; adapter=RankOne(base);attention.v_proj=adapter
    opt=torch.optim.AdamW([adapter.a,adapter.b],lr=.001,weight_decay=0)
    trace=[];model.train()
    for i in range(0,len(prefix),384):
        x=torch.tensor([prefix[i:i+384]])
        opt.zero_grad(set_to_none=True)
        loss=model(input_ids=x,labels=x,use_cache=False).loss
        loss.backward();opt.step();adapter.clamp()
        trace.append({'loss':float(loss.detach()),'delta_norm':adapter.norm()})
    model.eval()
    assert all(math.isfinite(x['loss']) and x['delta_norm']<=.150001 for x in trace)
    return attention,base,adapter,trace
def run(src,path,out,limit):
    st=time.perf_counter();torch.set_num_threads(4);torch.set_num_interop_threads(1)
    model_bytes,_=manifest('135M',path);tok=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
    cases=select(src,tok);data_s=time.perf_counter()-st
    t=time.perf_counter();model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,trust_remote_code=False,dtype=torch.float32).eval()
    for p in model.parameters():p.requires_grad_(False)
    params=sum(p.numel()*p.element_size() for p in model.parameters());basehash=weight_hash(model)
    setup=time.perf_counter()-t;out.mkdir(exist_ok=True,parents=True)
    timing={'data_s':data_s,'setup_s':setup,'model_file_bytes':model_bytes,'parameter_bytes':params,'base_sha':basehash}
    with (out/'receipt.jsonl').open('w') as f:
        for case,(qid,prefix,cont) in enumerate(cases[:limit]):
            a=time.perf_counter();scores=salience(model,prefix);salience_s=time.perf_counter()-a
            order=sorted(range(48),key=lambda i:(-scores[i],i));selections={'selected2048':sorted(order[:32]),'selected512':sorted(order[:8])}
            span2048=use_blocks(prefix,selections['selected2048']);span512=use_blocks(prefix,selections['selected512'])
            arms={}
            for name,sel,payload in [('zero',[],0),('full',prefix,6144),('recent2048',prefix[-2048:],4096),('selected2048',span2048,4096),('selected512',span512,1024)]:
                arms[name]=dict(evaluate(model,sel,cont),payload_bytes=payload,prefix_sha=tokenhash(sel))
            a=time.perf_counter();attention,base,adapter,trace=adapt(model,prefix);adapt_s=time.perf_counter()-a
            for name,sel,payload in [('adapter',[],3072),('hybrid',span512,4096)]:
                arms[name]=dict(evaluate(model,sel,cont),payload_bytes=payload,prefix_sha=tokenhash(sel))
            adapter_hash=hashlib.sha256(adapter.a.detach().numpy().tobytes()+adapter.b.detach().numpy().tobytes()).hexdigest()
            size=sum(p.numel()*p.element_size() for p in (adapter.a,adapter.b));assert size==3072
            attention.v_proj=base;del adapter
            assert weight_hash(model)==basehash
            row={'qid':qid,'prefix_sha':tokenhash(prefix),'continuation_sha':tokenhash(cont),'prefix_length':len(prefix),'continuation_length':len(cont),'salience':scores,'selection':selections,'training':trace,'adapter_sha':adapter_hash,'adapter_bytes':size,'arms':arms,'salience_s':salience_s,'adapt_s':adapt_s}
            f.write(json.dumps(row)+'\n');f.flush()
            timing['elapsed_s']=time.perf_counter()-st;timing['peak_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            (out/'timing.json').write_text(json.dumps(timing,indent=2)+'\n')
            print('case',case+1,'/',limit,'elapsed',round(timing['elapsed_s'],2),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('model',type=Path);p.add_argument('out',type=Path);p.add_argument('--limit',type=int,default=6);a=p.parse_args();run(a.source,a.model,a.out,a.limit)
