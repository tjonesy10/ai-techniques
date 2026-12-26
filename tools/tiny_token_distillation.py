"""X108 on-student-prefix actual restricted teacher token distillation, no effects."""
import argparse,gc,hashlib,itertools,json,math,random,resource,time
from pathlib import Path
import torch
from torch.nn import functional as F
from transformers import AutoModelForCausalLM,AutoTokenizer
from peft import LoraConfig,get_peft_model
from tools.few_label_specialization import token_batch,restricted_logits

ROOT=Path(__file__).resolve().parents[1]
CODES='ABCDEFGHS';ACT=CODES[:8];SEED=1080
DESC='A reverse order; B sort ascending; C rotate left; D rotate right; E negate; F absolute value; G add one; H double; S stop.'
def dataset():
    spec=json.loads((ROOT/'runs/X108-dev-001/templates.json').read_text())
    pairs=sorted((''.join(z) for z in itertools.product(ACT,repeat=2)),key=lambda x:(hashlib.sha256(('X108-pair:'+x).encode()).hexdigest(),x))
    out={}
    for name,ps in [('support',pairs[:40]),('test',pairs[40:])]:
        out[name]=[]
        for pair in ps:
            for i,tmpl in enumerate(spec['templates'][name]):
                d=spec['descriptions'][name]
                out[name].append(dict(id=f'{name}:{pair}:{i}',pair=pair,text=tmpl.format(a=d[pair[0]],b=d[pair[1]])))
    return out
def prompt(text,prefix):
    p='Translate the request into exactly two operations, in order, then stop. '+DESC+'\nRequest: '+text+'\nFirst:'
    if prefix:p+=' '+prefix[0]+'\nSecond:'
    if len(prefix)>1:p+=' '+prefix[1]+'\nNext:'
    return p
def load(p):return AutoModelForCausalLM.from_pretrained(p,local_files_only=True,trust_remote_code=False,dtype=torch.float32,use_safetensors=True)
def opts(pos):return CODES if pos==2 else ACT
def logits(m,t,ids,cases):
    out=[];tokens=[]
    m.eval()
    with torch.inference_mode():
        for i in range(0,len(cases),8):
            z=cases[i:i+8];x,mask=token_batch(t,[prompt(v['text'],v['prefix']) for v in z])
            q=restricted_logits(m,x,mask,ids).tolist()
            out.extend([v[:len(opts(len(c['prefix'])))] for v,c in zip(q,z,strict=True)])
            tokens.extend(mask.sum(1).tolist())
    return out,tokens
def sample(v,u):
    e=[math.exp(i-max(v)) for i in v];threshold=u*sum(e);s=0
    for i,a in enumerate(e):
        s+=a
        if threshold<s:return CODES[i]
    return CODES[len(v)-1]
def roll(m,t,ids,rows,stochastic=False,positions=3):
    result=[dict(id=r['id'],prefix='',logits=[],tokens=[]) for r in rows]
    rngs=[random.Random(108000+i) for i in range(len(rows))]
    start=time.perf_counter()
    for pos in range(positions):
        c=[dict(text=base['text'],prefix=r['prefix']) for base,r in zip(rows,result,strict=True)]
        q,toks=logits(m,t,ids,c)
        for i,(v,l) in enumerate(zip(q,toks,strict=True)):
            r=result[i];code=sample(v,rngs[i].random()) if stochastic else CODES[max(range(len(v)),key=lambda j:v[j])]
            r['logits'].append(v);r['tokens'].append(l);r['prefix']+=code
    return result,time.perf_counter()-start
def contexts(rows,rollout=None):
    return [dict(id=r['id'],text=r['text'],position=pos,prefix=(r['pair'] if rollout is None else rollout[i]['prefix'])[:pos],
                 target=(r['pair']+'S')[pos]) for i,r in enumerate(rows) for pos in range(3)]
def teacher_labels(m,t,ids,cs):
    st=time.perf_counter();v,ts=logits(m,t,ids,cs)
    return [dict(id=c['id'],position=c['position'],prefix=c['prefix'],logits=q,tokens=l) for c,q,l in zip(cs,v,ts,strict=True)],time.perf_counter()-st
def state_digest(m,trainable):
    h=hashlib.sha256()
    for name,p in m.named_parameters():
        if p.requires_grad==trainable:
            h.update(name.encode());h.update(p.detach().numpy().tobytes())
    return h.hexdigest()
def train(path,t,ids,cs,soft=None):
    st=time.perf_counter();torch.manual_seed(SEED)
    m=get_peft_model(load(path),LoraConfig(r=8,lora_alpha=16,lora_dropout=0,target_modules=['q_proj','v_proj'],bias='none',task_type='CAUSAL_LM'))
    params=[p for p in m.parameters() if p.requires_grad];f0=state_digest(m,False);a0=state_digest(m,True)
    setup=time.perf_counter()-st
    optim=torch.optim.AdamW(params,lr=.001,weight_decay=0)
    rng=random.Random(SEED);losses=[];tok=0;st=time.perf_counter();m.train()
    indices=list(range(len(cs)))
    for ep in range(2):
        order=indices.copy();rng.shuffle(order)
        for j in range(0,len(order),8):
            ix=order[j:j+8];batch=[cs[i] for i in ix]
            x,mask=token_batch(t,[prompt(c['text'],c['prefix']) for c in batch])
            raw=restricted_logits(m,x,mask,ids)
            allow=torch.ones_like(raw,dtype=torch.bool)
            target=torch.zeros_like(raw)
            for h,i in enumerate(ix):
                pos=cs[i]['position'];n=len(opts(pos));allow[h,n:]=False
                if soft is None:target[h,CODES.index(cs[i]['target'])]=1
                else:target[h,:n]=torch.softmax(torch.tensor(soft[i]['logits']),dim=0)
            lp=F.log_softmax(raw.masked_fill(~allow,-1e9),dim=-1)
            loss=-(target*lp).sum(1).mean()
            if not torch.isfinite(loss):raise ValueError('nonfinite loss')
            optim.zero_grad(set_to_none=True);loss.backward();optim.step()
            losses.append(float(loss.detach()));tok+=int(mask.sum())
    elapsed=time.perf_counter()-st;f1=state_digest(m,False);a1=state_digest(m,True)
    assert f0==f1 and a0!=a1
    return m,dict(setup_s=setup,train_s=elapsed,batches=len(losses),train_tokens=tok,
                  trainable_params=sum(p.numel() for p in params),adapter_bytes=sum(p.numel()*p.element_size() for p in params),
                  frozen_before=f0,frozen_after=f1,adapter_before=a0,adapter_after=a1,
                  initial_batch_loss=losses[0],final_batch_loss=losses[-1])
def metrics(rows,result):
    return dict(n=len(rows),first=sum(x['prefix'][0]==r['pair'][0] for r,x in zip(rows,result,strict=True)),
                second=sum(x['prefix'][1]==r['pair'][1] for r,x in zip(rows,result,strict=True)),
                pair=sum(x['prefix'][:2]==r['pair'] for r,x in zip(rows,result,strict=True)),
                stop=sum(x['prefix'][2]=='S' for x in result),
                strict=sum(x['prefix']==r['pair']+'S' for r,x in zip(rows,result,strict=True)))
def run(student,teacher,out):
    torch.set_num_threads(4);torch.set_num_interop_threads(1);torch.use_deterministic_algorithms(True);torch.manual_seed(SEED)
    started=time.perf_counter()
    t=AutoTokenizer.from_pretrained(student,local_files_only=True,trust_remote_code=False);t.padding_side='right'
    tt=AutoTokenizer.from_pretrained(teacher,local_files_only=True,trust_remote_code=False)
    tokens=[t.encode(' '+c,add_special_tokens=False) for c in CODES]
    assert tokens==[tt.encode(' '+c,add_special_tokens=False) for c in CODES] and all(len(x)==1 for x in tokens)
    ids=torch.tensor([x[0] for x in tokens])
    data=dataset();support=data['support'];test=data['test'];assert len(support)==80 and len(test)==72
    arms={}
    st=time.perf_counter();m=load(student);m.eval();ssetup=time.perf_counter()-st
    # Smoke parity on inert non-dataset text.
    x,mask=token_batch(t,['Choose a code:','Choose one operation:'])
    with torch.inference_mode():
        parity_s=float((m(input_ids=x,attention_mask=mask,use_cache=False).logits[torch.arange(2),mask.sum(1)-1][:,ids]-restricted_logits(m,x,mask,ids)).abs().max())
    assert parity_s<.0001
    pred,score_s=roll(m,t,ids,test);arms['student']=dict(predictions=pred,metrics=metrics(test,pred),score_s=score_s,info=dict(setup_s=ssetup))
    student_roll,collection_s=roll(m,t,ids,support,True,2)
    del m;gc.collect()
    off=contexts(support);on=contexts(support,student_roll)
    st=time.perf_counter();big=load(teacher);big.eval();tsetup=time.perf_counter()-st
    with torch.inference_mode():
        parity_t=float((big(input_ids=x,attention_mask=mask,use_cache=False).logits[torch.arange(2),mask.sum(1)-1][:,ids]-restricted_logits(big,x,mask,ids)).abs().max())
    assert parity_t<.0001
    pred,sc=roll(big,t,ids,test);arms['teacher']=dict(predictions=pred,metrics=metrics(test,pred),score_s=sc,info=dict(setup_s=tsetup))
    off_soft,off_s=teacher_labels(big,t,ids,off);on_soft,on_s=teacher_labels(big,t,ids,on)
    del big;gc.collect()
    print('teacher collected',collection_s,off_s,on_s,arms['teacher']['metrics'],flush=True)
    for arm,cs,soft in [('direct-gold',off,None),('direct-on',on,None),('teacher-off',off,off_soft),('teacher-on',on,on_soft)]:
        m,info=train(student,t,ids,cs,soft);pred,sc=roll(m,t,ids,test)
        rr,reps=roll(m,t,ids,test[:6])
        info['repeat_s']=reps;info['repeat_labels_equal']=all(a['prefix']==b['prefix'] for a,b in zip(pred,rr))
        info['repeat_logit_max_abs']=max(abs(a-b) for x,y in zip(pred,rr) for aa,bb in zip(x['logits'],y['logits']) for a,b in zip(aa,bb))
        info['teacher_contexts']=len(cs) if soft else 0
        info['teacher_prefix_s']=off_s if arm=='teacher-off' else (on_s if arm=='teacher-on' else 0.)
        info['student_collection_s']=collection_s if arm.endswith('-on') else 0.
        info['teacher_setup_s']=tsetup if soft else 0.
        arms[arm]=dict(predictions=pred,metrics=metrics(test,pred),score_s=sc,info=info)
        print(arm,arms[arm]['metrics'],info['train_s'],sc,flush=True)
        del m;gc.collect()
    result=dict(arms=arms,student_roll=student_roll,off_contexts=off,on_contexts=on,off_teacher=off_soft,on_teacher=on_soft,
                token_ids=ids.tolist(),parity_student=parity_s,parity_teacher=parity_t,
                student_collection_s=collection_s,teacher_off_s=off_s,teacher_on_s=on_s,teacher_setup_s=tsetup,
                elapsed_s=time.perf_counter()-started,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    out.write_text(json.dumps(result,separators=(',',':')))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('student',type=Path);p.add_argument('teacher',type=Path);p.add_argument('output',type=Path)
    a=p.parse_args();run(a.student,a.teacher,a.output)
