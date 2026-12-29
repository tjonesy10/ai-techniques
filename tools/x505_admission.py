"""Development-only frozen-model checkpoint admission."""
import argparse
import hashlib
import json
import resource
import time
from pathlib import Path

def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()

def ordered(seq, key, salt):
    return sorted(seq, key=lambda x: digest('X505|'+salt+'|'+key(x)))

def make_cases(source, old_tokenizer):
    from tools.x504_cases import cases
    excluded = {x['group'] for x in cases(source, old_tokenizer)}
    countries = [r for r in json.loads(source.read_bytes()) if r['independent'] is True]
    remaining = [r for r in countries if 'country:'+r['cca2'] not in excluded]
    capital = ordered([r for r in remaining if len(r['capital']) == 1], lambda r:r['cca2'], 'cap')[:16]
    used = {r['cca2'] for r in capital}
    regions = ['Africa','Americas','Asia','Europe']
    region = ordered([r for r in remaining if r['cca2'] not in used and r['region'] in regions],lambda r:r['cca2'],'region')[:16]
    cap_pool = sorted({r['capital'][0] for r in countries if len(r['capital'])==1})
    rows = []
    def add(kind,group,question,gold,decoys,i,raw):
        options = ordered(decoys, str, group)
        options.insert(i%4,gold)
        if len(set(options))!=4: raise ValueError('duplicate answer')
        rows.append(dict(kind=kind,domain='fact' if kind in ('capital','region') else 'math',group=group,question=question,options=options,gold=gold,raw=raw))
    for kind, selected in [('capital',capital),('region',region)]:
        if len(selected)!=16: raise ValueError('insufficient countries')
        for i,r in enumerate(selected):
            group='country:'+r['cca2']
            gold=r['capital'][0] if kind=='capital' else r['region']
            pool=cap_pool if kind=='capital' else regions
            decoys=ordered([v for v in pool if v!=gold],str,group+'decoys')[:3]
            question=f"What is the {'capital' if kind=='capital' else 'geographic region'} of {r['name']['common']}?"
            add(kind,group,question,gold,decoys,i,r['cca2'])
    for kind,op,pairs in [
        ('addition','+',[(a,b) for a in range(11,50) for b in range(a,50) if a+b<=96]),
        ('subtraction','-',[(a,b) for a in range(31,100) for b in range(11,a-10)])]:
        for i,(a,b) in enumerate(ordered(pairs,str,kind)[:16]):
            val=a+b if op=='+' else a-b
            group=f'arith:{kind}:{a}:{b}'
            add(kind,group,f'Calculate {a} {op} {b}.',str(val),[str(val+d) for d in (-2,1,3)],i,[a,b])
    if len(rows)!=64 or len({r['group'] for r in rows})!=64 or excluded.intersection(r['group'] for r in rows):
        raise ValueError('group overlap')
    return rows

def prompts(rows,tok):
    result=[]
    for row in rows:
        for rev in (False,True):
            opts=row['options'][::-1] if rev else row['options']
            question=row['question']+'\n'+'\n'.join(f'{k}. {v}' for k,v in zip('ABCD',opts))+'\nReply with only the letter of the correct answer.'
            for fmt in ('raw','chat'):
                prefix=question+'\nAnswer:' if fmt=='raw' else tok.apply_chat_template([{'role':'user','content':question}],tokenize=False,add_generation_prompt=True)
                ids=tok.encode(prefix,add_special_tokens=False)
                candidates=[]
                for c in 'ABCD':
                    full=tok.encode(prefix+(' ' if fmt=='raw' else '')+c,add_special_tokens=False)
                    if full[:-1]!=ids or len(full)!=len(ids)+1: raise ValueError(f'boundary {fmt}')
                    candidates.append(full[-1])
                if len(set(candidates))!=4 or len(ids)>160: raise ValueError('token contract')
                result.append(dict(group=row['group'],domain=row['domain'],kind=row['kind'],format=fmt,reverse=rev,ids=ids,candidates=candidates,gold=candidates[opts.index(row['gold'])]))
    return result

def verify_assets(root,tree):
    selected={'model.safetensors','config.json','tokenizer.json','tokenizer_config.json','generation_config.json','LICENSE'}
    records={}
    for x in json.loads(tree.read_text()):
        if x['path'] not in selected: continue
        p=root/x['path']; data=p.read_bytes()
        if len(data)!=x['size']: raise ValueError('source length')
        sha=hashlib.sha256(data).hexdigest()
        if x.get('lfs'):
            if sha!=x['lfs']['oid']: raise ValueError('LFS hash')
        elif hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=x['oid']:
            raise ValueError('blob hash')
        records[x['path']]={'sha256':sha,'bytes':len(data),'git_oid':x['oid']}
    if set(records)!=selected or records['model.safetensors']['sha256']!='fdf756fa7fcbe7404d5c60e26bff1a0c8b8aa1f72ced49e7dd0210fe288fb7fe':
        raise ValueError('manifest')
    config=json.loads((root/'config.json').read_text())
    if config['architectures']!=['Qwen2ForCausalLM'] or config['model_type']!='qwen2' or 'auto_map' in config: raise ValueError('architecture')
    return records

def run(args):
    import torch
    from transformers import AutoTokenizer,Qwen2ForCausalLM
    torch.set_num_threads(4)
    torch.manual_seed(505)
    assets=verify_assets(args.model,args.tree)
    if hashlib.sha256(args.old_tokenizer.read_bytes()).hexdigest()!='9ca9acddb6525a194ec8ac7a87f24fbba7232a9a15ffa1af0c1224fcd888e47c':raise ValueError('old tokenizer hash')
    tok=AutoTokenizer.from_pretrained(args.model,local_files_only=True,trust_remote_code=False)
    rows=make_cases(args.source,args.old_tokenizer)
    views=prompts(rows,tok)
    start=time.process_time()
    model=Qwen2ForCausalLM.from_pretrained(args.model,local_files_only=True,use_safetensors=True,torch_dtype=torch.float32,attn_implementation='eager').eval()
    load=time.process_time()-start
    preds=[]
    cpu=time.process_time()
    with torch.inference_mode():
        for i in range(0,len(views),8):
            batch=views[i:i+8]; n=max(len(r['ids']) for r in batch)
            inp=torch.tensor([r['ids']+[tok.pad_token_id]*(n-len(r['ids'])) for r in batch])
            mask=torch.tensor([[1]*len(r['ids'])+[0]*(n-len(r['ids'])) for r in batch])
            last=model.model(input_ids=inp,attention_mask=mask,use_cache=False).last_hidden_state[torch.arange(len(batch)),mask.sum(1)-1]
            logits=model.lm_head(last)
            if i==0:
                official=model(input_ids=inp[:2],attention_mask=mask[:2],use_cache=False).logits[torch.arange(2),mask[:2].sum(1)-1]
                error=float((official-logits[:2]).abs().max())
                if error>5e-4:raise ValueError(f'projection {error}')
            for row,lg in zip(batch,logits):
                cand=[float(lg[c]) for c in row['candidates']]
                preds.append(dict(group=row['group'],domain=row['domain'],kind=row['kind'],format=row['format'],reverse=row['reverse'],candidates=row['candidates'],gold=row['gold'],scores=cand,choice=row['candidates'][max(range(4),key=cand.__getitem__)],top=int(lg.argmax())))
    out=dict(assets=assets,case_hash=digest(json.dumps(views,sort_keys=True,separators=(',',':'))),params=sum(p.numel() for p in model.parameters()),projection_max_error=error,load_cpu_s=load,eval_cpu_s=time.process_time()-cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,predictions=preds)
    args.output.write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ('model','tree','source','old_tokenizer','output'): p.add_argument(name,type=Path)
    run(p.parse_args())
