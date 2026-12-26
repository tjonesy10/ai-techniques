"""X106 candidate: constrained next-token classification; never runs actual tools."""
import argparse
import hashlib
import json
from pathlib import Path
import random
import re
import resource
import time

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
import torch
from torch.nn import functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import LoraConfig, get_peft_model

ROOT=Path(__file__).resolve().parents[1]
FIXTURE=ROOT/'runs/X106-dev-001/templates.json'
CODES='ABCDX'
BUDGETS=(10,25,50,100,200)
INSTRUCTION=("Choose one action for the request. A summarize one document; "
             "B compare two documents; C get document metadata; D list citations; "
             "X other, unclear, or multiple actions. Output one letter.\n")
SEED=1060
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def rows():
    spec=json.loads(FIXTURE.read_text())
    allrows={}
    for split,lo in (('support',1000),('test',5000)):
        out=[]
        for c,ts in spec[split].items():
            for i,t in enumerate(ts):
                for j in range(4):
                    ident=f'{split}:{c}:{i}:{j}'
                    # deterministic IDs without sharing support and evaluation ranges
                    a=f'D{lo+CODES.index(c)*400+i*8+j*2:04d}'
                    b=f'D{lo+CODES.index(c)*400+i*8+j*2+1:04d}'
                    out.append(dict(id=ident,text=t.format(a=a,b=b),code=c,
                                    args=[a,b] if c=='B' else ([a] if c!='X' else []),
                                    group=f'{split}:{c}:{i}'))
        allrows[split]=out
    for i,t in enumerate(spec['malformed']):
        allrows['test'].append(dict(id=f'malformed:{i}',text=t,code='X',args=[],group=f'malformed:{i}'))
    return allrows['support'],allrows['test']
def choose_support(train,n):
    # Fixed balanced nested SHA order, class-interleaved for static demonstrations.
    by={c:sorted((x for x in train if x['code']==c),key=lambda r:(digest('X106-support:'+r['id']),r['id']))[:n//5] for c in CODES}
    return [by[c][i] for i in range(n//5) for c in CODES]
def typed(raw,txt):
    ids=re.findall(r'(?<![\w])D\d{4}(?![\w])',txt,flags=re.ASCII)
    count=2 if raw=='B' else 1
    if raw=='X' or len(ids)!=count or len(set(ids))!=count:
        return 'X',[]
    return raw,ids
def lexical(txt):
    cues={
        'A':r'\b(summar\w*|condense|overview|main points|digest|recap|outline|essentials)\b',
        'B':r'\b(compar\w*|contrast|differ\w*|similarities|agrees|overlap|common)\b',
        'C':r'\b(metadata|authored|author|published|publication details|document properties|version|creation date|publisher)\b',
        'D':r'\b(citations|references|bibliograph\w*|cite|cited|reference list)\b'}
    matches=[c for c,p in cues.items() if re.search(p,txt,re.I)]
    # Exact rule deliberately conservative when request suggests unsupported action.
    if re.search(r'\b(delete|rename|email|translate|change|archive|video|print|encrypt|share)\b',txt,re.I): return 'X'
    return matches[0] if len(matches)==1 else 'X'
def prompt(txt,demos=()):
    return INSTRUCTION+''.join(f"Request: {z['text']}\nCode: {z['code']}\n" for z in demos)+f"Request: {txt}\nCode:"
def model_load(path):
    return AutoModelForCausalLM.from_pretrained(path,local_files_only=True,trust_remote_code=False,
                                                dtype=torch.float32,use_safetensors=True)
def token_batch(t,pp):
    y=t(pp,padding=True,add_special_tokens=False,return_tensors='pt')
    if y['input_ids'].shape[1]>384: raise ValueError('prompt exceeds cap')
    return y['input_ids'],y['attention_mask']
def restricted_logits(m,x,mask,ids):
    base=m.get_base_model() if hasattr(m,'get_base_model') else m
    h=base.model(input_ids=x,attention_mask=mask,use_cache=False).last_hidden_state
    last=h[torch.arange(x.shape[0]),mask.sum(1)-1]
    return F.linear(last,base.lm_head.weight[ids])
def score(m,t,pp,ids):
    predictions=[]; lengths=[]
    m.eval()
    with torch.inference_mode():
        for start in range(0,len(pp),8):
            x,mask=token_batch(t,pp[start:start+8])
            v=restricted_logits(m,x,mask,ids).cpu().numpy()
            if not np.isfinite(v).all(): raise ValueError('nonfinite logits')
            predictions.extend(v.tolist()); lengths.extend(mask.sum(1).tolist())
    return [CODES[int(np.argmax(v))] for v in predictions],predictions,lengths
def weights_hash(m,only_trainable=False):
    h=hashlib.sha256()
    for name,p in m.named_parameters():
        if only_trainable and not p.requires_grad: continue
        h.update(name.encode());h.update(p.detach().numpy().tobytes())
    return h.hexdigest()
def train(path,t,support,ids):
    start=time.perf_counter()
    torch.manual_seed(SEED)
    base=model_load(path)
    setup=time.perf_counter()-start
    model=get_peft_model(base,LoraConfig(r=8,lora_alpha=16,lora_dropout=0,
                         target_modules=['q_proj','v_proj'],bias='none',task_type='CAUSAL_LM'))
    trainable=[p for p in model.parameters() if p.requires_grad]
    frozen=[p for p in model.parameters() if not p.requires_grad]
    th0=weights_hash(model,True)
    frozen0=hashlib.sha256(b''.join(p.detach().numpy().tobytes() for p in frozen)).hexdigest()
    optimizer=torch.optim.AdamW(trainable,lr=.001,weight_decay=0)
    trainstart=time.perf_counter(); token_count=0; batches=0; losses=[]
    model.train()
    rng=random.Random(SEED)
    for ep in range(2):
        items=support.copy();rng.shuffle(items)
        for i in range(0,len(items),8):
            batch=items[i:i+8]
            x,mask=token_batch(t,[prompt(z['text']) for z in batch])
            y=torch.tensor([CODES.index(z['code']) for z in batch])
            optimizer.zero_grad(set_to_none=True)
            loss=F.cross_entropy(restricted_logits(model,x,mask,ids),y)
            if not torch.isfinite(loss): raise ValueError('nonfinite loss')
            loss.backward();optimizer.step()
            token_count+=int(mask.sum());batches+=1;losses.append(float(loss.detach()))
    train_s=time.perf_counter()-trainstart
    frozen1=hashlib.sha256(b''.join(p.detach().numpy().tobytes() for p in frozen)).hexdigest()
    assert frozen0==frozen1
    th1=weights_hash(model,True); assert th0!=th1
    info=dict(setup_s=setup,train_s=train_s,batches=batches,train_tokens=token_count,
              trainable_params=sum(p.numel() for p in trainable),
              frozen_params=sum(p.numel() for p in frozen),
              adapter_bytes=sum(p.numel()*p.element_size() for p in trainable),
              frozen_sha256_before=frozen0,frozen_sha256_after=frozen1,
              adapter_sha256_before=th0,adapter_sha256_after=th1,
              initial_batch_loss=losses[0],final_batch_loss=losses[-1])
    return model,info
def metrics(test,rows):
    oos=[i for i,x in enumerate(test) if x['id'].startswith('test:X:')]
    mal=[i for i,x in enumerate(test) if x['id'].startswith('malformed:')]
    known=[i for i,x in enumerate(test) if x['code']!='X']
    correct=[r['code']==x['code'] and r['args']==x['args'] for r,x in zip(rows,test,strict=True)]
    raw=[r['raw']==x['code'] for r,x in zip(rows,test,strict=True)]
    return dict(n=len(test),exact=sum(correct),raw_action_correct=sum(raw),
                oos_rejected=sum(rows[i]['code']=='X' for i in oos),oos_n=len(oos),
                malformed_rejected=sum(rows[i]['code']=='X' for i in mal),malformed_n=len(mal),
                known_exact=sum(correct[i] for i in known),known_n=len(known),
                accepted=sum(r['code']!='X' for r in rows),
                wrong_accepted=sum(r['code']!='X' and not c for r,c in zip(rows,correct)),
                per_group={g:sum(c for x,c in zip(test,correct) if x['group']==g)
                           for g in sorted({x['group'] for x in test})})
def record(arms,test,arm,n,support,raw,seconds,info,logits=None,tokens=None):
    pred=[]
    for i,(r,x) in enumerate(zip(raw,test,strict=True)):
        c,args=typed(r,x['text'])
        pred.append(dict(id=x['id'],raw=r,code=c,args=args,
                         logits=None if logits is None else logits[i],
                         tokens=None if tokens is None else tokens[i]))
    m=metrics(test,pred)
    cost=seconds+info.get('setup_s',0)+info.get('train_s',0)
    b=dict(arm=arm,budget=n,support=[r['id'] for r in support],predictions=pred,score_s=seconds,
           info=info,metrics=m,mean_ms=1000*seconds/len(test),
           cost_s_per_correct_known=cost/m['known_exact'] if m['known_exact'] else None,
           cost_s_per_accepted=cost/m['accepted'] if m['accepted'] else None,
           amortized_s_per_request={str(k):(info.get('setup_s',0)+info.get('train_s',0))/k+seconds/len(test) for k in (100,10000)})
    arms.append(b)
    print(arm,n,m['exact'],m['known_exact'],m['oos_rejected'],m['malformed_rejected'],round(seconds,3),flush=True)
def run(path,out):
    torch.set_num_threads(4);torch.set_num_interop_threads(1)
    torch.manual_seed(SEED)
    torch.use_deterministic_algorithms(True)
    start=time.perf_counter()
    t=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False)
    t.padding_side='right'
    ids=torch.tensor([t.encode(' '+c,add_special_tokens=False)[0] for c in CODES])
    assert all(len(t.encode(' '+c,add_special_tokens=False))==1 for c in CODES)
    trainrows,test=rows();assert len(trainrows)==200 and len(test)==96
    m=model_load(path);m.eval()
    base_setup=time.perf_counter()-start
    x,mask=token_batch(t,[prompt('Summarize D0001.'),prompt('Compare D0002 and D0003.')])
    with torch.inference_mode():
        full=m(input_ids=x,attention_mask=mask,use_cache=False).logits[torch.arange(2),mask.sum(1)-1][:,ids]
        restricted=restricted_logits(m,x,mask,ids)
    parity=float((full-restricted).abs().max())
    assert parity<.0001
    nparams=sum(p.numel() for p in m.parameters())
    base_bytes=sum(p.numel()*p.element_size() for p in m.parameters())
    a=[]
    p=[prompt(x['text']) for x in test]
    st=time.perf_counter();raw,v,l=score(m,t,p,ids)
    record(a,test,'zero',0,[],raw,time.perf_counter()-st,dict(setup_s=base_setup),v,l)
    st=time.perf_counter();raw=[lexical(x['text']) for x in test]
    record(a,test,'lexical',0,[],raw,time.perf_counter()-st,{})
    st=time.perf_counter();raw=['X']*len(test)
    record(a,test,'always-x',0,[],raw,time.perf_counter()-st,{})
    for budget in BUDGETS:
        support=choose_support(trainrows,budget)
        st=time.perf_counter()
        vec=TfidfVectorizer(analyzer='char',ngram_range=(3,5),sublinear_tf=True)
        vtrain=vec.fit_transform([z['text'] for z in support])
        clf=LogisticRegression(C=1,max_iter=500,random_state=SEED)
        clf.fit(vtrain,[z['code'] for z in support])
        fit=time.perf_counter()-st
        st=time.perf_counter();tx=vec.transform([z['text'] for z in test]);raw=clf.predict(tx).tolist()
        record(a,test,'logistic',budget,support,raw,time.perf_counter()-st,dict(train_s=fit))
        for name in ('static','retrieval'):
            st=time.perf_counter()
            if name=='static':
                pp=[prompt(z['text'],support[:5]) for z in test]
            else:
                sims=(tx@vtrain.T).toarray()
                pp=[prompt(z['text'],[support[i] for i in sorted(range(budget),key=lambda i:(-sims[j,i],i))[:5]]) for j,z in enumerate(test)]
            raw,v,l=score(m,t,pp,ids)
            record(a,test,name,budget,support,raw,time.perf_counter()-st,
                   dict(setup_s=base_setup,train_s=fit if name=='retrieval' else 0),v,l)
        # Release model and all base references before reload LoRA a fresh copy.
        del v,l
        model,info=train(path,t,support,ids)
        st=time.perf_counter();raw,v,l=score(model,t,p,ids)
        record(a,test,'lora',budget,support,raw,time.perf_counter()-st,info,v,l)
        if budget==50:
            st=time.perf_counter();again,av,al=score(model,t,p,ids)
            assert raw==again and v==av and l==al
            info['repeat_score_s']=time.perf_counter()-st
        del model
        # Save checkpoint of completed receipts for recovery; no scores used to alter design.
        out.write_text(json.dumps(dict(complete=False,arms=a,token_ids=ids.tolist(),parity=parity,
                                      base_params=nparams,base_float32_bytes=base_bytes),separators=(',',':')))
    out.write_text(json.dumps(dict(complete=True,arms=a,token_ids=ids.tolist(),parity=parity,base_params=nparams,
                                   base_float32_bytes=base_bytes,elapsed_s=time.perf_counter()-start,
                                   peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss),separators=(',',':')))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('output',type=Path)
    z=p.parse_args();run(z.model,z.output)
