"""X118 frozen local span specialist, not generative QA or truth authorization."""
import argparse, hashlib, json, re, resource, time
from pathlib import Path
import numpy as np
import torch
from transformers import AutoTokenizer, AutoModelForQuestionAnswering
try:
    from tools.longmemeval_compact_reader import select, prepare, norm, span, digest, manifest
    from tools.longmemeval_evidence_retrieval import BM25, sha
except ModuleNotFoundError:
    from longmemeval_compact_reader import select, prepare, norm, span, digest, manifest
    from longmemeval_evidence_retrieval import BM25, sha
ROOT=Path(__file__).resolve().parents[1]
MODES=('oracle','retrieved','latest','distractor')
THRESHOLDS=(0.,.5,1.,2.,4.,8.)
def cases(src):
    old,_=select(src);allrows=json.load(src.open());exclude={r['question_id'] for r in old}
    for category in ('knowledge-update','temporal-reasoning','multi-session'):
        ranked=sorted((r for r in allrows if r['question_type']==category and not r['question_id'].endswith('_abs')),key=lambda r:(digest('X113:'+r['question_id']),r['question_id']))
        exclude.update(r['question_id'] for r in ranked[:6])
    fresh=[]
    for category in ('knowledge-update','temporal-reasoning'):
        eligible=[]
        for r in allrows:
            a=r['answer']
            if r['question_id'] in exclude or r['question_id'].endswith('_abs') or r['question_type']!=category or not isinstance(a,str) or '\n' in a or not 1<=len(norm(a).split())<=8:continue
            if any(span(norm(a),norm(t['content'])) for sid,s in zip(r['haystack_session_ids'],r['haystack_sessions'],strict=True) if sid in r['answer_session_ids'] for t in s if t['role']=='user'):eligible.append(r)
        fresh.extend(sorted(eligible,key=lambda r:(digest('X118:'+r['question_id']),r['question_id']))[:10])
    assert len(fresh)==20
    return [('old',i,c) for i,c in enumerate(old)]+[('fresh',i,c) for i,c in enumerate(fresh)]
def lexical(question,chunks):
    sentences=[s.strip() for c in chunks for s in re.split(r'(?<=[.!?])\s+',c['text']) if s.strip()]
    return ' '.join(sentences[int(np.argmax(BM25(sentences).score(question)))].split()[:4]) if sentences else ''
def candidate(case,chunks,tok,model):
    if not chunks:return [],None,None,0,0.
    qs=[f"Question date: {case['question_date']}. {case['question']}"]*len(chunks)
    prefixes=[f"[{c['date']}] " for c in chunks]
    contexts=[prefix+c['text'] for prefix,c in zip(prefixes,chunks,strict=True)]
    enc=tok(qs,contexts,max_length=384,truncation='only_second',padding=True,return_offsets_mapping=True,return_tensors='pt')
    offsets=enc.pop('offset_mapping').tolist()
    seqs=[enc.sequence_ids(i) for i in range(len(chunks))]
    start=time.perf_counter()
    with torch.inference_mode():res=model(**enc)
    forward=time.perf_counter()-start
    starts=res.start_logits.numpy();ends=res.end_logits.numpy();records=[];best={}
    for i,(ch,prefix,offset,seq,s,e) in enumerate(zip(chunks,prefixes,offsets,seqs,starts,ends,strict=True)):
        pos=[j for j,((a,b),sid) in enumerate(zip(offset,seq,strict=True)) if sid==1 and a>=len(prefix) and b>a]
        loc=[(j,offset[j][0]-len(prefix),offset[j][1]-len(prefix)) for j in pos]
        for x,(j,a,_) in enumerate(loc):
            for k,_,b in loc[x:x+12]:
                if k-j>=12:break
                txt=ch['text'][a:b];key=norm(txt)
                if not key:continue
                score=float(s[j])+float(e[k])-float(s[0])-float(e[0])
                item={'score':score,'ord':ch['ord'],'start':a,'end':b,'output':txt,'norm':key}
                rank=(-score,ch['ord'],a,b)
                if key not in best or rank<best[key][0]:best[key]=(rank,item)
        records.append({'ord':ch['ord'],'sha':digest(ch['text']),'input_ids':enc['input_ids'][i].tolist(),'mask':enc['attention_mask'][i].tolist(),'offsets':offset,'sequences':seq,'start_logits':s.tolist(),'end_logits':e.tolist()})
    ranked=sorted(best.values(),key=lambda z:z[0]);top=ranked[0][1] if ranked else None
    gap=top['score']-ranked[1][1]['score'] if len(ranked)>=2 else None
    return records,top,gap,int(enc['attention_mask'].sum()),forward
def gate(rows):
    old=[r for r in rows if r['cohort']=='old' and r['mode']=='retrieved'];assert len(old)==18
    stats=[]
    for t in THRESHOLDS:
        selected=[r for r in old if r['top'] is not None and (r['gap'] is None or r['gap']>=t)]
        correct=sum(r['exact'] for r in selected);wrong=len(selected)-correct
        stats.append({'threshold':t,'correct':correct,'wrong':wrong,'eligible':correct>=3 and correct/len(selected)>=.8 if selected else False})
    feasible=[r for r in stats if r['eligible']]
    return (min(feasible,key=lambda r:(-r['correct'],r['threshold']))['threshold'] if feasible else None),stats
def run(src,model135,qa,out,repeat):
    st=time.perf_counter();torch.set_num_threads(4);torch.set_num_interop_threads(1)
    selected=cases(src);data_load=time.perf_counter()-st
    if repeat:selected=[x for x in selected if x[1]<2]
    manifest('135M',model135)
    for name,r in json.loads((ROOT/'runs/X118-heldout-001/assets.json').read_text()).items():
        assert (qa/name).stat().st_size==r['bytes'] and sha(qa/name)==r['sha256']
    tokenizer=AutoTokenizer.from_pretrained(model135,local_files_only=True,trust_remote_code=False)
    t=time.perf_counter()
    tok=AutoTokenizer.from_pretrained(qa,local_files_only=True,trust_remote_code=False,use_fast=True)
    model=AutoModelForQuestionAnswering.from_pretrained(qa,local_files_only=True,trust_remote_code=False,dtype=torch.float32).eval()
    setup=time.perf_counter()-t;out.mkdir(exist_ok=True,parents=True);allrows=[];prep_total=forward_total=0.;tokens=0
    with (out/'receipt.jsonl').open('w') as f:
        for cohort,i,case in selected:
            t=time.perf_counter()
            packs=prepare(case,tokenizer)
            modes={m:packs[m][0] for m in MODES[:-1]}
            modes['distractor']=[c for c in modes['retrieved'] if c['sid'] not in case['answer_session_ids']]
            prep_total+=time.perf_counter()-t
            for mode,chunks in modes.items():
                raw,top,gap,n,elapsed=candidate(case,chunks,tok,model);forward_total+=elapsed;tokens+=n
                gold=norm(case['answer']);baseline=lexical(case['question'],chunks)
                row={'cohort':cohort,'index':i,'qid':case['question_id'],'type':case['question_type'],'mode':mode,'chunks':raw,'top':top,'gap':gap,
                     'exact':bool(top and top['norm']==gold),'gold_span':any(span(gold,norm(c['text'])) for c in chunks),'lexical':baseline,'lexical_exact':norm(baseline)==gold}
                f.write(json.dumps(row,separators=(',',':'))+'\n');allrows.append(row)
            f.flush();print(cohort,i+1,'elapsed',round(time.perf_counter()-st,2),flush=True)
    if not repeat:
        threshold,stats=gate(allrows);(out/'calibration.json').write_text(json.dumps({'threshold':threshold,'stats':stats},indent=2)+'\n')
    (out/'timing.json').write_text(json.dumps({'data_load_s':data_load,'setup_s':setup,'pack_s':prep_total,'forward_s':forward_total,'tokens':tokens,'elapsed_s':time.perf_counter()-st,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'parameter_count':sum(v.numel() for v in model.parameters())},indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('model135',type=Path);p.add_argument('qa',type=Path);p.add_argument('out',type=Path);p.add_argument('--repeat',action='store_true');a=p.parse_args();run(a.source,a.model135,a.qa,a.out,a.repeat)
