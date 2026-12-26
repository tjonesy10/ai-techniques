"""X107: two-step frozen-model proposal, public checks, finite-domain exact evaluation."""
import argparse, collections, itertools, json, math, random, resource, time
from pathlib import Path
import torch
from torch.nn import functional as F
from transformers import AutoModelForCausalLM, AutoTokenizer

CODES='ABCDEFGH'
PROGRAMS=[''.join(x) for x in itertools.product(CODES,repeat=2)]
DOMAIN=list(itertools.product(range(-2,3), repeat=3))
REGIMES={'narrow':[(0,1,2),(1,1,2)],'rich':[(-2,0,1),(2,-1,0)]}
DESCRIPTION=('A reverse order; B sort ascending; C rotate left once; D rotate right once; '
             'E negate each number; F absolute value each number; G increment each by one; H double each number.')
def op(c,x):
    if c=='A':return x[::-1]
    if c=='B':return tuple(sorted(x))
    if c=='C':return x[1:]+x[:1]
    if c=='D':return x[-1:]+x[:-1]
    if c=='E':return tuple(-i for i in x)
    if c=='F':return tuple(abs(i) for i in x)
    if c=='G':return tuple(i+1 for i in x)
    if c=='H':return tuple(2*i for i in x)
    raise ValueError(c)
def apply(program,x):return op(program[1],op(program[0],tuple(x)))
def task_rows():
    out=[]
    for pair in PROGRAMS:
        for regime,examples in REGIMES.items():
            public=[(x,apply(pair,x)) for x in examples]
            out.append(dict(index=len(out),target=pair,regime=regime,public=public))
    return out
def prompt(public):
    return ('Exactly two operations in order transform a list of three integers. Choose two letters. '
        +DESCRIPTION+'\n'+''.join(f'{list(x)} -> {list(y)}\n' for x,y in public)+'First:')
def logits_batch(m,t,ids,prompts):
    result=[];lengths=[]
    with torch.inference_mode():
        for offset in range(0,len(prompts),8):
            z=t(prompts[offset:offset+8],padding=True,add_special_tokens=False,return_tensors='pt')
            if z['input_ids'].shape[1]>384:raise ValueError('context too long')
            hidden=m.model(**z,use_cache=False).last_hidden_state
            final=hidden[torch.arange(len(z['input_ids'])),z['attention_mask'].sum(1)-1]
            v=F.linear(final,m.lm_head.weight[ids])
            if not torch.isfinite(v).all():raise ValueError('nonfinite logit')
            result.extend(v.tolist());lengths.extend(z['attention_mask'].sum(1).tolist())
    return result,lengths
def sample(logits,u):
    high=max(logits);weights=[math.exp(x-high) for x in logits];threshold=u*sum(weights);running=0.
    for c,w in zip(CODES,weights):
        running+=w
        if threshold<running:return c
    return CODES[-1]
def argmax(v):return CODES[max(range(8),key=lambda i:v[i])]
def matches(program,public):
    return all([apply(program,x)==tuple(y) for x,y in public])
def exact_behavior(program):
    return tuple(apply(program,x) for x in DOMAIN)
def verified(pool,public,all_checks=False):
    answer=None;checked=0
    for p in pool:
        checked+=1
        if matches(p,public) and answer is None:
            answer=p
            if not all_checks:break
    return answer,checked,2*checked
def decide(row,arm,programs,public,all_checks=False):
    st=time.perf_counter()
    if arm=='majority':
        counts=collections.Counter(programs);selected=max(programs,key=lambda p:counts[p]);examined=len(programs);checks=0
    elif arm=='greedy':
        selected=programs[0];examined=1;checks=0
    else:
        selected,examined,checks=verified(programs,public,all_checks)
    return dict(selected=selected,draws=examined,example_checks=checks,proof_evals=0,check_s=time.perf_counter()-st)
def exact_safe(public):
    st=time.perf_counter();passing=[p for p in PROGRAMS if matches(p,public)]
    signatures={exact_behavior(p) for p in passing}
    chosen=passing[0] if len(signatures)==1 else None
    return dict(selected=chosen,draws=64,example_checks=128,proof_evals=len(passing)*125,
                visible_matches=len(passing),equiv_classes=len(signatures),check_s=time.perf_counter()-st)
def all_decisions(row):
    public=row['public'];g=row['greedy'];pool=row['pool'];uniform=row['uniform'];d={}
    d['greedy']=decide(row,'greedy',[g],public)
    d['greedy-verified']=decide(row,'verify',[g],public)
    for n in (1,2,4,8):
        d[f'majority/{n}']=decide(row,'majority',pool[:n],public)
        d[f'model-verified/{n}']=decide(row,'verify',pool[:n],public)
        d[f'uniform-verified/{n}']=decide(row,'verify',uniform[:n],public)
    d['fixed-eight']=decide(row,'verify',pool,public,True)
    d['exact-first']=decide(row,'verify',PROGRAMS,public)
    d['exact-safe']=exact_safe(public)
    return d
def evaluate(rows):
    metrics={};st=time.perf_counter()
    for row in rows:
        truth=exact_behavior(row['target'])
        row['pool_semantic_valid']=sum(exact_behavior(p)==truth for p in row['pool'])
        row['pool_visible_valid']=sum(matches(p,row['public']) for p in row['pool'])
        row['pool_unique']=len(set(row['pool']))
        for name,receipt in row['decisions'].items():
            p=receipt['selected'];correct=p is not None and exact_behavior(p)==truth
            receipt.update(correct=correct,visible_pass=p is not None and matches(p,row['public']))
            for reg in ('all',row['regime']):
                k=f'{reg}:{name}'
                m=metrics.setdefault(k,dict(n=0,correct=0,wrong=0,abstain=0,visible_pass=0,draws=0,example_checks=0,proof_evals=0,check_s=0))
                m['n']+=1;m['correct']+=int(correct);m['wrong']+=int(p is not None and not correct);m['abstain']+=int(p is None)
                m['visible_pass']+=int(receipt['visible_pass'])
                for f in ('draws','example_checks','proof_evals','check_s'):m[f]+=receipt[f]
    return metrics,time.perf_counter()-st
def run(path,out,limit=None):
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True)
    start=time.perf_counter()
    tok=AutoTokenizer.from_pretrained(path,local_files_only=True,trust_remote_code=False);tok.padding_side='right'
    codes=[tok.encode(' '+x,add_special_tokens=False) for x in CODES]
    if any(len(c)!=1 for c in codes):raise ValueError('non-single code')
    ids=torch.tensor([x[0] for x in codes])
    model=AutoModelForCausalLM.from_pretrained(path,dtype=torch.float32,local_files_only=True,trust_remote_code=False,use_safetensors=True);model.eval()
    setup=time.perf_counter()-start
    rows=task_rows()[:limit]
    pp=[prompt(x['public']) for x in rows]
    st=time.perf_counter();first,ft=logits_batch(model,tok,ids,pp);first_s=time.perf_counter()-st
    cp=[];keys=[];randoms=[]
    for i,(row,v,l) in enumerate(zip(rows,first,ft,strict=True)):
        rng=random.Random(107000+row['index']);uv=[(rng.random(),rng.random()) for _ in range(8)]
        selected=[sample(v,u) for u,_ in uv];g=argmax(v)
        row.update(first_logits=v,first_tokens=l,first_choices=selected,greedy_first=g)
        randoms.append(uv)
        for f in sorted(set(selected+[g])):
            cp.append(pp[i]+' '+f+'\nSecond:');keys.append((i,f))
    st=time.perf_counter();second,tt=logits_batch(model,tok,ids,cp);second_s=time.perf_counter()-st
    for (i,f),v,l in zip(keys,second,tt,strict=True):
        rows[i].setdefault('second_logits',{})[f]=v
        rows[i].setdefault('second_tokens',{})[f]=l
    for row,uv in zip(rows,randoms,strict=True):
        g=row['greedy_first'];row['greedy']=g+argmax(row['second_logits'][g])
        row['pool']=[f+sample(row['second_logits'][f],uv[j][1]) for j,f in enumerate(row['first_choices'])]
        rng=random.Random(207000+row['index']);row['uniform']=[rng.choice(CODES)+rng.choice(CODES) for _ in range(8)]
        row['decisions']=all_decisions(row)
    caps=[row['decisions']['model-verified/8']['draws'] for row in rows]
    random.Random(307000).shuffle(caps)
    for row,k in zip(rows,caps,strict=True):
        row['random_cap']=k
        row['decisions']['matched-random']=decide(row,'verify',row['pool'][:k],row['public'],True)
    metrics,eval_s=evaluate(rows)
    result=dict(rows=rows,metrics=metrics,token_ids=ids.tolist(),model_params=sum(p.numel() for p in model.parameters()),
                setup_s=setup,first_s=first_s,second_s=second_s,first_contexts=len(rows),second_contexts=len(keys),
                first_tokens=sum(ft),second_tokens=sum(tt),evaluation_s=eval_s,elapsed_s=time.perf_counter()-start,
                peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    out.write_text(json.dumps(result,separators=(',',':')))
    print({k:v for k,v in result.items() if k not in ('rows','metrics')})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('model',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--limit',type=int,default=None);z=p.parse_args();run(z.model,z.output,z.limit)
