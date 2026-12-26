"""Frozen prompt grid with native single-token tool proposals and disjoint test."""
import argparse,collections,hashlib,json,math,pathlib,resource,time,re
import torch
from transformers import AutoModelForCausalLM,AutoTokenizer
from tools.x136_run import name_text
PROMPTS=[
"Select the tool that best matches the request. Return only one choice letter.",
"Choose a tool only if its stated purpose directly serves the request. If none applies, select N. Return only one choice letter.",
"Choose a tool only if its stated purpose directly serves the request. If none applies, select N. Return only one choice letter.",
"Match the user goal to a tool purpose. If no tool matches, choose N. Return a single letter."]
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def hashtext(s):return hashlib.sha256(s.encode()).hexdigest()
def lines(p):return [json.loads(x) for x in p.read_text().splitlines() if x]
def pick(assets,prev):
    x136,x137,x138,x139=prev;summary=lambda n:read(pathlib.Path(f'runs/{n}-heldout-001/summary.json'))
    for p,n in zip(prev,('X136','X137','X138','X139')):assert sha(p)==summary(n)['receipt_sha256'],n
    old=read(x136)['methods']['lexical']['ranked'];cal={r['id'] for r in old if r['split']=='calibration'}
    excluded={r['id'] for r in old}|{r['id'] for r in read(x137)['rows']}|{r['id'] for r in read(x138)['rows']}|{r['id'] for r in read(x139)['rows']}
    a={r['id']:r['ground_truth'] for r in lines(assets/'answers.json')}
    pools={'dev':[],'test':[]};counts={}
    for cohort,f in [('relevant','multiple.json'),('irrelevant','irrelevance.json')]:
        eligible={'dev':[],'test':[]}
        for r in lines(assets/f):
            fs=r['function'];q=r['question']
            if len(q)!=1 or len(q[0])!=1 or q[0][0].get('role')!='user' or not isinstance(q[0][0].get('content'),str):continue
            if not (2 if cohort=='relevant' else 1)<=len(fs)<=5:continue
            if any(not isinstance(f.get('name'),str) or not f['name'] or not isinstance(f.get('description'),str) or not isinstance(f.get('parameters'),dict) for f in fs):continue
            names=[f['name'] for f in fs]
            if len(names)!=len(set(names)):continue
            target=None
            if cohort=='relevant':
                g=a.get(r['id'],[])
                if len(g)!=1 or len(g[0])!=1:continue
                target=next(iter(g[0]))
                if target not in names:continue
            dest='dev' if r['id'] in cal else 'test' if r['id'] not in excluded else None
            if dest:eligible[dest].append(dict(id=r['id'],cohort=cohort,text=q[0][0]['content'],functions=fs,target=target))
        for split,n in [('dev',24),('test',48)]:
            e=eligible[split];e.sort(key=lambda r:hashtext('X142'+split+':'+r['id']));counts[cohort+'_'+split]=len(e);assert len(e)>=n;pools[split]+=e[:n]
    return pools,counts
def prompt(c,variant,reverse,tok):
    fs=c['functions'][::-1] if reverse else c['functions'];names=[f['name'] for f in fs];opts=[]
    for i,f in enumerate(fs):
        desc=' '.join(f['description'].split()[:8 if variant==3 else 16]);line=f'{chr(65+i)}. {f["name"]}: {desc}'
        if variant==2:
            prop=f['parameters'].get('properties',{});line+='; arguments: '+', '.join(list(prop)[:6] if isinstance(prop,dict) else [])
        opts.append(line)
    opts.append('N. No applicable tool')
    content=PROMPTS[variant]+'\nRequest: '+' '.join(c['text'].split()[:48])+'\nOptions:\n'+'\n'.join(opts)
    message=tok.apply_chat_template([dict(role='user',content=content)],tokenize=False,add_generation_prompt=True)+'Choice:'
    return message,names+[None]
def lexical(c):
    def bag(s):return collections.Counter(re.findall(r'[a-z0-9]+',s.lower()))
    q=bag(' '.join(c['text'].split()[:48]));qn=math.sqrt(sum(v*v for v in q.values()))
    scores=[]
    for f in c['functions']:
        d=bag(name_text(f['name'])+' '+' '.join(f['description'].split()[:16]));den=qn*math.sqrt(sum(v*v for v in d.values()));scores.append(sum(v*d[k] for k,v in q.items())/den if den else 0.)
    best=max(range(len(scores)),key=scores.__getitem__);return c['functions'][best]['name'] if scores[best]>0 else None
def summarize(rows,variants):
    out={}
    for v in variants:
        counts=collections.Counter();tokens=0
        for r in rows:
            p=[r['variants'][str(v)][str(o)] for o in (0,1)];names=[x['choice'] for x in p];valid=all(not x['held'] for x in p);tokens+=sum(x['tokens'] for x in p if not x['held'])
            correct=[not x['held'] and x['choice']==r['target'] for x in p]
            counts['forward_correct']+=correct[0];counts['reverse_correct']+=correct[1];counts['both_correct']+=all(correct);counts['flips']+=valid and names[0]!=names[1];counts['held_orders']+=sum(x['held'] for x in p)
            group=r['cohort'];counts[group+'_n']+=1;counts[group+'_both_correct']+=all(correct)
            agreed=valid and names[0]==names[1]
            if agreed and names[0] is not None:
                counts['agreed_drafts']+=1;counts['agreed_correct']+=r['target']==names[0];counts['agreed_wrong']+=r['target']!=names[0]
                counts['irrelevant_drafts']+=r['target'] is None
            elif agreed:counts['agreed_n']+=1
            else:counts['agreement_held']+=1
        d=dict(counts);d.update(tokens=tokens,agreement_precision=counts['agreed_correct']/counts['agreed_drafts'] if counts['agreed_drafts'] else None,agreement_coverage=counts['agreed_correct']/counts['relevant_n'],agreement_irrelevance_rejection=1-counts['irrelevant_drafts']/counts['irrelevant_n'])
        # Ensure stable zero-valued fields even if no category occurs.
        for k in ['forward_correct','reverse_correct','both_correct','flips','held_orders','relevant_n','irrelevant_n','relevant_both_correct','irrelevant_both_correct','agreed_drafts','agreed_correct','agreed_wrong','irrelevant_drafts','agreed_n','agreement_held']:d.setdefault(k,0)
        out[str(v)]=d
    lex=dict(correct=sum(r['lexical']==r['target'] for r in rows),relevant_correct=sum(r['lexical']==r['target'] for r in rows if r['cohort']=='relevant'),irrelevant_reject=sum(r['lexical'] is None for r in rows if r['cohort']=='irrelevant'))
    return out,lex
def choose(stats):return max(map(int,stats),key=lambda v:(stats[str(v)]['both_correct'],stats[str(v)]['irrelevant_both_correct'],-stats[str(v)]['tokens'],-v))
def main(assets,prev,model,split,selection,out):
    t=time.perf_counter();manifest=read(pathlib.Path('runs/X106-dev-001/assets.json'))
    for f,v in manifest.items():assert sha(model/f)==v['sha256']
    for f,v in read(pathlib.Path('runs/X136-heldout-001/assets.json')).items():
        if f in ('multiple.json','answers.json','irrelevance.json'):assert sha(assets/f)==v['sha256']
    pools,counts=pick(assets,prev);cases=pools[split]
    # Development only can choose; test consumes the committed variant selection.
    if split=='dev':variants=[0,1,2,3]
    else:
        selected=read(selection);assert selected['development_receipt_sha256']==sha(pathlib.Path('/tmp/x142-dev/receipt.json'))
        variants=sorted({0,selected['winner']})
    prep=time.perf_counter()-t;tt=time.perf_counter();torch.set_num_threads(4);torch.set_num_interop_threads(1)
    tok=AutoTokenizer.from_pretrained(model,local_files_only=True,trust_remote_code=False);net=AutoModelForCausalLM.from_pretrained(model,local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float32).eval()
    tok.pad_token=tok.eos_token;tok.padding_side='left';ids={l:tok.encode(' '+l,add_special_tokens=False) for l in 'ABCDEN'};assert all(len(v)==1 for v in ids.values()) and len({v[0] for v in ids.values()})==6
    ids={k:v[0] for k,v in ids.items()};load_s=time.perf_counter()-tt
    rows=[dict(id=c['id'],cohort=c['cohort'],target=c['target'],truncated=len(c['text'].split())>48,lexical=lexical(c),variants={str(v):{} for v in variants}) for c in cases]
    tasks=[]
    for i,c in enumerate(cases):
        for v in variants:
            for order in (0,1):
                msg,names=prompt(c,v,order,tok);labels='ABCDE'[:len(names)-1]+'N';opts=list(labels);assert len(opts)==len(names)
                tokens=tok.encode(msg,add_special_tokens=False);r=dict(prompt_hash=hashtext(msg),tokens=len(tokens),labels=opts,names=names,held=len(tokens)>512,logits=None,choice=None)
                rows[i]['variants'][str(v)][str(order)]=r
                if not r['held']:tasks.append((tokens,r))
    tt=time.perf_counter()
    for j in range(0,len(tasks),8):
        b=tasks[j:j+8];batch=tok.pad({'input_ids':[x[0] for x in b]},padding=True,return_tensors='pt');position=(batch.attention_mask.cumsum(1)-1).clamp_min(0)
        with torch.inference_mode():
            h=net.model(**batch,position_ids=position,use_cache=False).last_hidden_state[:,-1,:]
            logits=net.lm_head(h).float()
        for i,(_,r) in enumerate(b):
            ls=logits[i,[ids[l] for l in r['labels']]].tolist();r['logits']=ls;r['choice']=r['names'][max(range(len(ls)),key=ls.__getitem__)]
    forward_s=time.perf_counter()-tt
    assert sha(model/'model.safetensors')==manifest['model.safetensors']['sha256']
    metrics,lex=summarize(rows,variants);result=dict(rows=rows,metrics=metrics,lexical=lex,counts=counts,token_ids=ids,variants=variants,model_sha256=manifest['model.safetensors']['sha256'])
    if split=='dev':result.update(winner=choose(metrics))
    else:
        w=metrics[str(selected['winner'])];b=metrics['0']
        result.update(winner=selected['winner'],gates=dict(improvement=w['both_correct']>=b['both_correct']+10,irrelevance=w['irrelevant_both_correct']>=.9*w['irrelevant_n'],relevant=w['relevant_both_correct']>=.7*w['relevant_n'],agreement=w['agreement_precision'] is not None and w['agreement_precision']>=.9 and w['agreement_coverage']>=.5 and w['agreement_irrelevance_rejection']>=.9))
    out.mkdir(exist_ok=True,parents=True);(out/'receipt.json').write_text(json.dumps(result,sort_keys=True,separators=(',',':'))+'\n')
    timing=dict(prep_s=prep,model_load_s=load_s,forward_s=forward_s,wall_s=time.perf_counter()-t,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,parameters=sum(p.numel() for p in net.parameters()),prompts=len(tasks))
    (out/'timing.json').write_text(json.dumps(timing,indent=2)+'\n');print(json.dumps(dict(metrics=metrics,lexical=lex,winner=result['winner'],gates=result.get('gates'),timing=timing),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('assets','x136','x137','x138','x139','model'):p.add_argument(k,type=pathlib.Path)
    p.add_argument('split',choices=['dev','test']);p.add_argument('selection',type=pathlib.Path);p.add_argument('out',type=pathlib.Path)
    a=p.parse_args();main(a.assets,[a.x136,a.x137,a.x138,a.x139],a.model,a.split,a.selection,a.out)
