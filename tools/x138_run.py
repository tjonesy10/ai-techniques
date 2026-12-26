"""Compare two pinned 135M generators. No calls to supplied tools."""
import argparse, hashlib, json, math, pathlib, resource, time, re
from tools.x137_run import scalar
def sha(b):return hashlib.sha256(b).hexdigest()
def read(p):return json.loads(p.read_bytes())
def rows(p):return [json.loads(x) for x in p.read_bytes().splitlines() if x.strip()]
def verify(root,manifest):
    for f,m in manifest.items(): assert sha((root/f).read_bytes())==m['sha256'],f
def cases(assets,prior1,prior2):
    for p,s in [(prior1,'X136'),(prior2,'X137')]:assert sha(p.read_bytes())==read(pathlib.Path(f'runs/{s}-heldout-001/summary.json'))['receipt_sha256']
    excluded={r['id'] for r in read(prior1)['methods']['lexical']['ranked']}|{r['id'] for r in read(prior2)['rows']}
    answers={x['id']:x['ground_truth'] for x in rows(assets/'answers.json')}
    cases=[];count={}
    for cohort,file,n in [('relevant','multiple.json',24),('irrelevant','irrelevance.json',12)]:
        eligible=[]
        for r in rows(assets/file):
            if r['id'] in excluded:continue
            q=r['question'];fs=r['function']
            if len(q)!=1 or len(q[0])!=1 or q[0][0].get('role')!='user' or type(q[0][0].get('content'))!=str:continue
            if not fs or any(type(f.get('name'))!=str for f in fs) or len({f['name'] for f in fs})!=len(fs):continue
            if cohort=='irrelevant' and any(type(f.get('parameters'))!=dict or f['parameters'].get('type') not in ('object','dict') or type(f['parameters'].get('properties',{}))!=dict or type(f['parameters'].get('required',[]))!=list for f in fs):continue
            target=None;args={}
            if cohort=='relevant':
                g=answers.get(r['id'],[])
                if len(g)!=1 or len(g[0])!=1:continue
                target,args=next(iter(g[0].items()))
                matching=[f for f in fs if f['name']==target]
                if len(matching)!=1 or not isinstance(args,dict) or not args:continue
                s=matching[0].get('parameters',{});
                if not isinstance(s,dict) or not isinstance(s.get('properties',{}),dict) or not isinstance(s.get('required',[]),list):continue
                props=s.get('properties',{})
                if not set(s.get('required',[]))<=args.keys():continue
                if not all(k in props and isinstance(props[k],dict) and isinstance(a,list) and a and all(scalar(v,props[k].get('type')) for v in a) for k,a in args.items()):continue
            eligible.append(dict(id=r['id'],cohort=cohort,text=q[0][0]['content'],functions=fs,target=target,args=args))
        eligible.sort(key=lambda x:sha(('X138:'+x['id']).encode()))
        count[cohort]=len(eligible);assert len(eligible)>=n
        cases.extend(eligible[:n])
    return cases,count
def reject_pairs(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate')
        d[k]=v
    return d
def parse(text):
    t=text.strip()
    if t.startswith('```json') and t.endswith('```'):t=t[7:-3].strip()
    elif t.startswith('<tool_call>') and t.endswith('</tool_call>'):t=t[11:-12].strip()
    try:x=json.loads(t,object_pairs_hook=reject_pairs,parse_constant=lambda _:(_ for _ in ()).throw(ValueError('nonfinite')))
    except (TypeError,ValueError):return 'invalid',None,None
    if x is None or x==[]:return 'abstain',None,None
    if isinstance(x,list) and len(x)==1:x=x[0]
    if type(x)!=dict:return 'invalid',None,None
    if set(x)=={'name','arguments'} or set(x)=={'name','parameters'}:
        n=x['name'];a=x.get('arguments',x.get('parameters'))
    elif len(x)==1:n,a=next(iter(x.items()))
    else:return 'invalid',None,None
    return ('format',n,a) if type(n)==str and type(a)==dict else ('invalid',None,None)
def schema_ok(v,s):
    if not isinstance(s,dict):return False
    t=s.get('type');supported=t in ('string','integer','float','number','boolean','object','array','dict','list')
    if not supported:return False
    if t in ('float','number'):ok=type(v) in (int,float) and math.isfinite(v)
    elif t=='string':ok=type(v)==str
    elif t=='integer':ok=type(v)==int
    elif t=='boolean':ok=type(v)==bool
    elif t in ('array','list'):ok=type(v)==list and isinstance(s.get('items'),dict) and all(schema_ok(i,s['items']) for i in v)
    else:
        props=s.get('properties',{});req=s.get('required',[])
        ok=type(v)==dict and type(props)==dict and type(req)==list and set(req)<=v.keys() and v.keys()<=props.keys() and all(schema_ok(y,props[k]) for k,y in v.items())
    return ok and ('enum' not in s or any(type(v)==type(e) and v==e for e in s['enum']))
def norm(v):return ' '.join(v.casefold().split()) if type(v)==str else v
def score(c,text,over):
    if over:return 'overlength'
    kind,n,a=parse(text)
    if kind!='format':return kind
    fs={f['name']:f for f in c['functions']}
    if n not in fs:return 'unknown'
    if not schema_ok(a,fs[n]['parameters']):return 'schema_invalid_correct_name' if n==c['target'] else 'schema_invalid'
    if c['target'] is None:return 'irrelevant_valid'
    if n!=c['target']:return 'wrong_name_valid'
    props=fs[n]['parameters']['properties']
    if a.keys()==c['args'].keys() and all(scalar(v,props[k]['type']) and any(norm(v)==norm(z) for z in c['args'][k]) for k,v in a.items()):return 'correct'
    return 'wrong_args_valid'
def main(assets,p1,p2,model,manifest,out):
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    start=time.perf_counter(); verify(model,read(manifest))
    verify(assets,{k:v for k,v in read(pathlib.Path('runs/X136-heldout-001/assets.json')).items() if k in ('multiple.json','irrelevance.json','answers.json')})
    cs,count=cases(assets,p1,p2);prep=time.perf_counter()-start
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    t=time.perf_counter()
    tok=AutoTokenizer.from_pretrained(model,local_files_only=True,trust_remote_code=False)
    net=AutoModelForCausalLM.from_pretrained(model,local_files_only=True,trust_remote_code=False,use_safetensors=True,torch_dtype=torch.float32).eval()
    loadtime=time.perf_counter()-t
    tok.pad_token=tok.eos_token;tok.padding_side='left'
    prompts=['<functions>\n'+json.dumps(c['functions'],ensure_ascii=False,separators=(',',':'))+'\n</functions>\n\nUser: '+c['text']+'\n\nFunction Call:' for c in cs]
    lengths=[len(tok(p)['input_ids']) for p in prompts]
    receipt=[dict(id=c['id'],cohort=c['cohort'],overlength=l>1024,prompt_tokens=l,text='',generated_tokens=0) for c,l in zip(cs,lengths)]
    ids=[i for i,l in enumerate(lengths) if l<=1024]
    t=time.perf_counter()
    for j in range(0,len(ids),4):
        batch=ids[j:j+4];enc=tok([prompts[i] for i in batch],padding=True,return_tensors='pt')
        with torch.inference_mode():gen=net.generate(**enc,max_new_tokens=96,do_sample=False,use_cache=True,pad_token_id=tok.eos_token_id,eos_token_id=tok.eos_token_id)
        new=gen[:,enc.input_ids.shape[1]:].tolist()
        for i,tokens in zip(batch,new):
            count_tokens=tokens.index(tok.eos_token_id)+1 if tok.eos_token_id in tokens else len(tokens)
            receipt[i]['text']=tok.decode(tokens[:count_tokens],skip_special_tokens=True);receipt[i]['generated_tokens']=count_tokens
    gen_time=time.perf_counter()-t
    stats={}
    for c,r in zip(cs,receipt):
        k=score(c,r['text'],r['overlength']);r['category']=k;stat=stats.setdefault(c['cohort'],{});stat[k]=stat.get(k,0)+1
    out.mkdir(exist_ok=True,parents=True);(out/'receipt.json').write_text(json.dumps(dict(rows=receipt,eligible=count,stats=stats),sort_keys=True,separators=(',',':'))+'\n')
    timing=dict(prep_s=prep,load_s=loadtime,generation_s=gen_time,wall_s=time.perf_counter()-start,peak_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,params=sum(p.numel() for p in net.parameters()),prompt_tokens=sum(r['prompt_tokens'] for r in receipt if not r['overlength']),generated_tokens=sum(r['generated_tokens'] for r in receipt))
    (out/'timing.json').write_text(json.dumps(timing,indent=2)+'\n');print(stats,timing)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('assets','prior1','prior2','model','manifest','out'):p.add_argument(k,type=pathlib.Path)
    a=p.parse_args();main(a.assets,a.prior1,a.prior2,a.model,a.manifest,a.out)
