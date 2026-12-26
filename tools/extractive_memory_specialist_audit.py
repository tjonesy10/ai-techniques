"""Independent selector/context reconstruction and span enumeration from local logits."""
import argparse, copy, hashlib, json, re, time, math
from collections import defaultdict,Counter
from pathlib import Path
from transformers import AutoTokenizer
try:
    from tools.longmemeval_compact_reader_audit import construct, hexdigest, tokens, contains
    from tools.longmemeval_evidence_retrieval_audit import bm25, sha
except ModuleNotFoundError:
    from longmemeval_compact_reader_audit import construct, hexdigest, tokens, contains
    from longmemeval_evidence_retrieval_audit import bm25, sha
ROOT=Path(__file__).resolve().parents[1]
ARMS=('oracle','retrieved','latest','distractor')
def choose(src):
    assert sha(src)=='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
    data=json.load(src.open());assert len(data)==500
    excluded=set()
    for cat in ('knowledge-update','temporal-reasoning','multi-session'):
        q=sorted((hexdigest('X113:'+r['question_id']),r['question_id']) for r in data if r['question_type']==cat and not r['question_id'].endswith('_abs'))
        excluded.update(x[1] for x in q[:6])
    eligible=defaultdict(list)
    for r in data:
        a=r['answer']; q=r['question_id'];cat=r['question_type']
        if q in excluded or q.endswith('_abs') or cat not in ('knowledge-update','temporal-reasoning') or type(a)!=str or '\n' in a or not 1<=len(tokens(a))<=8:continue
        if any(contains(tokens(a),tokens(t['content'])) for i,sid in enumerate(r['haystack_session_ids']) if sid in r['answer_session_ids'] for t in r['haystack_sessions'][i] if t['role']=='user'):eligible[cat].append(r)
    old=[];fresh=[]
    for cat,n in (('knowledge-update',10),('temporal-reasoning',8)):
        ordered=sorted(eligible[cat],key=lambda r:(hexdigest('X114:'+r['question_id']),r['question_id']))
        old.extend(ordered[:n])
        new=sorted(ordered[n:],key=lambda r:(hexdigest('X118:'+r['question_id']),r['question_id']))
        fresh.extend(new[:10])
    assert len(old)==18 and len(fresh)==20
    return [('old',i,c) for i,c in enumerate(old)]+[('fresh',i,c) for i,c in enumerate(fresh)]
def reconstruct(row,cohort,index,case,mode,chunks,tok):
    assert (row['cohort'],row['index'],row['qid'],row['type'],row['mode'])==(cohort,index,case['question_id'],case['question_type'],mode)
    raw=row['chunks'];assert len(raw)==len(chunks)
    phrases=[];spans=0
    if chunks:
        q=f"Question date: {case['question_date']}. {case['question']}"
        text=[f'[{c[3]}] {c[4]}' for c in chunks]
        enc=tok([q]*len(chunks),text,max_length=384,truncation='only_second',padding=True,return_offsets_mapping=True)
        for i,(r,c) in enumerate(zip(raw,chunks,strict=True)):
            assert r['ord']==list(c[:3]) and r['sha']==hexdigest(c[4])
            assert r['input_ids']==enc['input_ids'][i] and r['mask']==enc['attention_mask'][i]
            assert r['offsets']==[list(v) for v in enc['offset_mapping'][i]] and r['sequences']==enc.sequence_ids(i)
            st=r['start_logits'];en=r['end_logits'];assert len(st)==len(en)==len(r['input_ids']) and all(math.isfinite(x) for x in st+en)
            prefix=len(f'[{c[3]}] ');off=r['offsets'];seq=r['sequences']
            for j in range(len(off)):
                a,b=off[j]
                if seq[j]!=1 or a<prefix or b<=a:continue
                for k in range(j,min(j+12,len(off))):
                    aa,bb=off[k]
                    if seq[k]!=1 or aa<prefix or bb<=aa:continue
                    start=a-prefix;end=bb-prefix
                    phrase=c[4][start:end]; normalized=' '.join(tokens(phrase))
                    if not normalized:continue
                    assert 0<=start<end<=len(c[4])
                    score=st[j]+en[k]-st[0]-en[0]
                    phrases.append((-score,c[:3],start,end,normalized,phrase));spans+=1
    sorted_spans=sorted(phrases);unique=[];seen=set()
    for s in sorted_spans:
        if s[4] not in seen:seen.add(s[4]);unique.append(s)
    expected=None;gap=None
    if unique:
        v=unique[0];expected={'score':-v[0],'ord':list(v[1]),'start':v[2],'end':v[3],'output':v[5],'norm':v[4]}
        if len(unique)>1:gap=unique[1][0]-v[0]
    assert expected==row['top'] and gap==row['gap'],(cohort,index,mode)
    a=tokens(case['answer'])
    assert row['exact']==bool(expected and tokens(expected['output'])==a)
    assert row['gold_span']==any(contains(a,tokens(c[4])) for c in chunks)
    sentences=[s.strip() for c in chunks for s in re.split(r'(?<=[.!?])\s+',c[4]) if s.strip()]
    rel=bm25(sentences,case['question']) if sentences else []
    base=' '.join(sentences[max(range(len(rel)),key=lambda i:(rel[i],-i))].split()[:4]) if sentences else ''
    assert base==row['lexical'] and (tokens(base)==a)==row['lexical_exact']
    return spans
def audit(src,original,qa,out):
    started=time.perf_counter()
    cases=choose(src)
    packtok=AutoTokenizer.from_pretrained(original,local_files_only=True,trust_remote_code=False)
    tok=AutoTokenizer.from_pretrained(qa,local_files_only=True,trust_remote_code=False,use_fast=True)
    rows=[json.loads(l) for l in (out/'receipt.jsonl').open()];assert len(rows)==len(cases)*len(ARMS)
    counts=defaultdict(Counter);span_count=0
    for i,(cohort,index,case) in enumerate(cases):
        pack=construct(case,packtok);modes={m:pack[m][1] for m in ARMS[:-1]}
        modes['distractor']=[c for c in modes['retrieved'] if c[5] not in case['answer_session_ids']]
        for j,mode in enumerate(ARMS):
            row=rows[i*4+j];span_count+=reconstruct(row,cohort,index,case,mode,modes[mode],tok)
            if i==0 and j==0:
                def corrupt(m):
                    q=copy.deepcopy(row);m(q)
                    try:reconstruct(q,cohort,index,case,mode,modes[mode],tok)
                    except (AssertionError,IndexError,KeyError,ValueError):return True
                    return False
                controls={
                   'qid':corrupt(lambda r:r.update(qid='wrong')),
                   'context':corrupt(lambda r:r['chunks'][0].update(sha='wrong')),
                   'offset':corrupt(lambda r:r['chunks'][0]['offsets'][0].__setitem__(0,99)),
                   'proposal':corrupt(lambda r:r.update(top=None)),
                   'exact':corrupt(lambda r:r.update(exact=not r['exact'])),
                   'gap':corrupt(lambda r:r.update(gap=-100))}
                assert all(controls.values())
        if i%5==0:print('audited case',i,flush=True)
    old=[r for r in rows if r['cohort']=='old' and r['mode']=='retrieved']
    stats=[]
    for t in (0.,.5,1.,2.,4.,8.):
        accepted=[r for r in old if r['top'] and (r['gap'] is None or r['gap']>=t)]
        right=sum(r['exact'] for r in accepted);wrong=len(accepted)-right
        stats.append({'threshold':t,'correct':right,'wrong':wrong,'eligible':right>=3 and right>=.8*len(accepted)})
    possible=[s for s in stats if s['eligible']]
    threshold=sorted(possible,key=lambda s:(-s['correct'],s['threshold']))[0]['threshold'] if possible else None
    assert json.loads((out/'calibration.json').read_text())=={'threshold':threshold,'stats':stats}
    for r in rows:
        accept=threshold is not None and r['top'] is not None and (r['gap'] is None or r['gap']>=threshold)
        for typ in ('all',r['type']):
            c=counts[(r['cohort'],r['mode'],typ)]
            c.update({'n':1,'correct':int(r['exact']),'wrong':int(not r['exact'] and bool(r['top'])),'abstain':int(not r['top']),'gold_span':int(r['gold_span']),'lexical_correct':int(r['lexical_exact']),'gate_correct':int(accept and r['exact']),'gate_wrong':int(accept and not r['exact']),'gate_abstain':int(not accept)})
    o=counts['old','oracle','all'];fo=counts['fresh','oracle','all'];fr=counts['fresh','retrieved','all']
    gates={'old_oracle':o['correct']>=9,'fresh_oracle':fo['correct']>=10,'fresh_retrieved':fr['correct']>=8,'fresh_gate':threshold is not None and fr['gate_correct']>=6 and fr['gate_wrong']<=2 and fr['gate_correct']>=.75*fr['correct']}
    rec={'decisions':len(rows),'candidate_spans':span_count,'counts':{'|'.join(k):dict(v) for k,v in counts.items()},'threshold':threshold,'stats':stats,'gates':gates,'controls':controls,'receipt_sha':sha(out/'receipt.jsonl'),'audit_s':time.perf_counter()-started}
    (out/'audit.json').write_text(json.dumps(rec,indent=2)+'\n');print(json.dumps({'gates':gates,'decisions':len(rows),'candidate_spans':span_count,'threshold':threshold,'audit_s':rec['audit_s']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('original',type=Path);p.add_argument('qa',type=Path);p.add_argument('out',type=Path);a=p.parse_args();audit(a.source,a.original,a.qa,a.out)
