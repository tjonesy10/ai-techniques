"""X114: fixed extractive longitudinal memory QA with local compact readers."""
import argparse, gc, hashlib, json, re, resource, time
from pathlib import Path
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
try:
    from tools.longmemeval_evidence_retrieval import BM25, collapse, rank, sha, SOURCE_HASH
except ModuleNotFoundError:
    from longmemeval_evidence_retrieval import BM25, collapse, rank, sha, SOURCE_HASH

ROOT=Path(__file__).resolve().parents[1]
MODES=('none','oracle','retrieved','latest')
MODELS=('135M','360M')
SYSTEM="Answer the question using only the memory snippets. If the answer is not supported, answer UNKNOWN. Return only the short answer, without explanation."
def norm(s): return ' '.join(re.findall('[a-z0-9]+',s.casefold()))
def span(s,t): return bool(s) and (' '+s+' ') in (' '+t+' ')
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def select(path):
    assert path.stat().st_size==277383467 and sha(path)==SOURCE_HASH
    rows=json.load(path.open()); assert len(rows)==500
    old=set()
    for ty in ('knowledge-update','temporal-reasoning','multi-session'):
        x=sorted((r for r in rows if r['question_type']==ty and not r['question_id'].endswith('_abs')),key=lambda r:(digest('X113:'+r['question_id']),r['question_id']))
        old.update(r['question_id'] for r in x[:6])
    selected=[]; eligible={}
    for ty,n in [('knowledge-update',10),('temporal-reasoning',8)]:
        v=[]
        for r in rows:
            if r['question_type']!=ty or r['question_id'] in old or r['question_id'].endswith('_abs'): continue
            a=r['answer']
            if not isinstance(a,str) or '\n' in a or not 1<=len(norm(a).split())<=8:continue
            if any(span(norm(a),norm(t['content'])) for sid,s in zip(r['haystack_session_ids'],r['haystack_sessions'],strict=True) if sid in r['answer_session_ids'] for t in s if t['role']=='user'):v.append(r)
        eligible[ty]=len(v)
        selected.extend(sorted(v,key=lambda r:(digest('X114:'+r['question_id']),r['question_id']))[:n])
    assert len(selected)==18
    return selected,eligible
def manifest(model,path):
    p=ROOT/'runs'/('X106-dev-001' if model=='135M' else 'X108-dev-001')/'assets.json'
    d=json.load(p.open())
    for k,v in d.items(): assert (path/k).stat().st_size==v['bytes'] and sha(path/k)==v['sha256'],k
    return d['model.safetensors']['bytes'],d['tokenizer.json']['sha256']
def prompt(case,chunks,tok):
    snippets='\n'.join(f"[{v['date']}] {v['text']}" for v in chunks) if chunks else '(none)'
    user=f"Question date: {case['question_date']}\nQuestion: {case['question']}\nMemory snippets:\n{snippets}"
    p=tok.apply_chat_template([{'role':'system','content':SYSTEM},{'role':'user','content':user}],tokenize=False,add_generation_prompt=True)
    return tok(p,add_special_tokens=False)['input_ids'],digest(p)
def prepare(case,tok):
    ids=case['haystack_session_ids'];sessions=case['haystack_sessions'];dates=case['haystack_dates']
    assert len(ids)==len(sessions)==len(dates)
    full=[' '.join(' '.join(t['content'].split()) for t in s) for s in sessions]
    best=rank(collapse(ids,BM25(full).score(case['question'])))[:5]
    latest=sorted(best,key=lambda k:k);latest=[max(latest,key=lambda k:max(d for sid,d in zip(ids,dates) if sid==k))]
    selections={'none':[],'oracle':sorted(set(case['answer_session_ids'])),'retrieved':best,'latest':latest}
    packs={}
    for mode in MODES:
        chunks=[]
        for i,(sid,s,date) in enumerate(zip(ids,sessions,dates,strict=True)):
            if sid not in selections[mode]:continue
            for j,t in enumerate(s):
                if t['role']!='user':continue
                w=t['content'].split()
                for k,l in enumerate(range(0,len(w),80)):
                    chunks.append({'ord':[i,j,k],'date':date,'text':' '.join(w[l:l+80]),'sid':sid})
        if chunks:
            scores=BM25([x['text'] for x in chunks]).score(case['question'])
            chunks=[chunks[i] for i in sorted(range(len(chunks)),key=lambda i:(-scores[i],chunks[i]['ord']))]
        included=[]
        for ch in chunks:
            test=sorted(included+[ch],key=lambda x:(x['date'],x['ord']))
            if len(prompt(case,test,tok)[0])<=1024:included=test
            if len(included)==8:break
        tokens,h=prompt(case,included,tok); assert len(tokens)<=1024
        packs[mode]=(included,tokens,h,selections[mode])
    return packs
def score(case,chunks,out):
    a=norm(case['answer']);b=norm(out); abstain=b in ('','unknown')
    exact=b==a and not abstain
    return {'exact':exact,'abstain':abstain,'gold_output_span':span(a,b),
            'grounded':not abstain and any(span(b,norm(c['text'])) for c in chunks),
            'gold_context_span':any(span(a,norm(c['text'])) for c in chunks),
            'gold_session_present':any(c['sid'] in case['answer_session_ids'] for c in chunks)}
def run(source,paths,out,limit):
    t0=time.perf_counter();torch.set_num_threads(4);torch.set_num_interop_threads(1)
    cases,eligible=select(source);load=time.perf_counter()-t0;out.mkdir(exist_ok=True,parents=True)
    tok=AutoTokenizer.from_pretrained(paths[0],local_files_only=True,trust_remote_code=False);tok.padding_side='left'
    manifests=[manifest(model,path) for model,path in zip(MODELS,paths,strict=True)]
    assert manifests[0][1]==manifests[1][1]
    packs=[]; prep=[]
    for case in cases[:limit]:
        st=time.perf_counter();packs.append(prepare(case,tok));prep.append(time.perf_counter()-st)
    timing={'data_load_s':load,'prepare_s':prep,'models':{},'eligible':eligible}
    for name,path,m in zip(MODELS,paths,manifests,strict=True):
        st=time.perf_counter()
        model=AutoModelForCausalLM.from_pretrained(path,local_files_only=True,trust_remote_code=False,dtype=torch.float32).eval()
        setup=time.perf_counter()-st; params=sum(v.numel()*v.element_size() for v in model.parameters())
        mt={'setup_s':setup,'file_bytes':m[0],'parameter_bytes':params,'batch_s':[]}
        timing['models'][name]=mt
        with (out/f'{name}.jsonl').open('w') as f, torch.inference_mode():
            for j,(case,pack) in enumerate(zip(cases[:limit],packs,strict=True)):
                raw=[pack[mode][1] for mode in MODES];size=max(map(len,raw)); pad=tok.pad_token_id
                inp=torch.tensor([[pad]*(size-len(x))+x for x in raw]);mask=torch.tensor([[0]*(size-len(x))+[1]*len(x) for x in raw])
                st=time.perf_counter();generated=model.generate(input_ids=inp,attention_mask=mask,max_new_tokens=16,do_sample=False,pad_token_id=pad)
                mt['batch_s'].append(time.perf_counter()-st)
                for i,mode in enumerate(MODES):
                    ids=generated[i,size:].tolist()
                    if tok.eos_token_id in ids:ids=ids[:ids.index(tok.eos_token_id)+1]
                    answer=tok.decode(ids,skip_special_tokens=True)
                    chunks,tokens,h,selected=pack[mode]
                    row={'qid':case['question_id'],'type':case['question_type'],'mode':mode,'model':name,'selected':selected,
                         'chunks':[{'ord':c['ord'],'sha':digest(c['text'])} for c in chunks],'prompt_sha':h,'input_tokens':len(tokens),'generated_ids':ids,'output':answer,'metrics':score(case,chunks,answer)}
                    f.write(json.dumps(row,ensure_ascii=True)+'\n')
                f.flush()
                print(name,j+1,'/',limit,'batch seconds',round(mt['batch_s'][-1],3),flush=True)
                timing['elapsed_s']=time.perf_counter()-t0;timing['peak_kib']=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
                (out/'timing.json').write_text(json.dumps(timing,indent=2)+'\n')
        del model;gc.collect()
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('model135',type=Path);p.add_argument('model360',type=Path);p.add_argument('out',type=Path);p.add_argument('--limit',type=int,default=18)
    a=p.parse_args();run(a.source,[a.model135,a.model360],a.out,a.limit)
