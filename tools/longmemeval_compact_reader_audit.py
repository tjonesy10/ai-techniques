"""X114 separate source/context/scoring audit, not independent model inference."""
import argparse, copy, hashlib, json, re, time
from collections import Counter, defaultdict
from pathlib import Path
from transformers import AutoTokenizer
try:
    from tools.longmemeval_evidence_retrieval_audit import bm25, order, sha
except ModuleNotFoundError:
    from longmemeval_evidence_retrieval_audit import bm25, order, sha
ROOT=Path(__file__).resolve().parents[1]
MODES=('none','oracle','retrieved','latest')
MODELS=('135M','360M')
def tokens(s): return re.findall(r'[a-z0-9]+',s.casefold())
def contains(needle,hay):
    return bool(needle) and any(hay[i:i+len(needle)]==needle for i in range(len(hay)-len(needle)+1))
def hexdigest(x):return hashlib.sha256(x.encode('utf-8')).hexdigest()
def selected(src):
    assert sha(src)=='d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442'
    allrows=json.load(src.open());assert len(allrows)==500
    exclusions=set()
    for category in ['knowledge-update','temporal-reasoning','multi-session']:
        ranked=sorted((hexdigest('X113:'+x['question_id']),x['question_id']) for x in allrows if x['question_type']==category and not x['question_id'].endswith('_abs'))
        exclusions.update(q for _,q in ranked[:6])
    candidates=defaultdict(list)
    for x in allrows:
        q=x['question_id'];a=x['answer'];cat=x['question_type']
        if cat not in ('knowledge-update','temporal-reasoning') or q in exclusions or q.endswith('_abs') or not isinstance(a,str) or '\n' in a:continue
        aw=tokens(a)
        if len(aw)<1 or len(aw)>8:continue
        flattened=[tokens(turn['content']) for i,sid in enumerate(x['haystack_session_ids']) if sid in x['answer_session_ids'] for turn in x['haystack_sessions'][i] if turn['role']=='user']
        if any(contains(aw,h) for h in flattened):candidates[cat].append((hexdigest('X114:'+q),q,x))
    return [x for cat,n in [('knowledge-update',10),('temporal-reasoning',8)] for _,_,x in sorted(candidates[cat],key=lambda y:y[:2])[:n]]
def render(c,rows,tok):
    st='\n'.join('[{}] {}'.format(z[3],z[4]) for z in rows) or '(none)'
    msg=[{'role':'system','content':'Answer the question using only the memory snippets. If the answer is not supported, answer UNKNOWN. Return only the short answer, without explanation.'},{'role':'user','content':'Question date: {}\nQuestion: {}\nMemory snippets:\n{}'.format(c['question_date'],c['question'],st)}]
    text=tok.apply_chat_template(msg,tokenize=False,add_generation_prompt=True)
    return len(tok.encode(text,add_special_tokens=False)),hexdigest(text)
def construct(c,tok):
    ids=c['haystack_session_ids'];sessions=c['haystack_sessions'];dates=c['haystack_dates']
    docs=[' '.join(w for t in s for w in t['content'].split()) for s in sessions]
    chosen=order(ids,list(range(len(ids))),bm25(docs,c['question']))[:5]
    newest=min(chosen,key=lambda sid:(-max(int(re.sub('[^0-9]','',dates[i])) for i,k in enumerate(ids) if k==sid),sid))
    sels={'none':[],'oracle':sorted(set(c['answer_session_ids'])),'retrieved':chosen,'latest':[newest]}
    results={}
    for arm,sel in sels.items():
        options=[]
        for i,sid in enumerate(ids):
            if sid not in sel:continue
            for j,turn in enumerate(sessions[i]):
                if turn['role']!='user':continue
                w=turn['content'].split()
                options.extend((i,j,k//80,dates[i],' '.join(w[k:k+80]),sid) for k in range(0,len(w),80))
        rel=bm25([z[4] for z in options],c['question']) if options else []
        ranked=sorted(zip(rel,options),key=lambda z:(-z[0],z[1][:3]))
        final=[]
        for _,z in ranked:
            test=sorted(final+[z],key=lambda r:(r[3],r[:3]))
            if render(c,test,tok)[0]<=1024:final=test
            if len(final)>=8:break
        ln,h=render(c,final,tok)
        results[arm]=(sel,final,ln,h)
    return results
def expected(c,model,mode,pack,ids,tok):
    assert isinstance(ids,list) and 1<=len(ids)<=16
    assert all(isinstance(i,int) and 0<=i<len(tok) for i in ids)
    assert tok.eos_token_id not in ids[:-1]
    sel,rows,ln,h=pack
    output=tok.decode(ids,skip_special_tokens=True); a=tokens(c['answer']); b=tokens(output)
    abstain=b in [[],['unknown']]; exact=not abstain and a==b
    m={'exact':exact,'abstain':abstain,'gold_output_span':contains(a,b),
       'grounded':not abstain and any(contains(b,tokens(z[4])) for z in rows),
       'gold_context_span':any(contains(a,tokens(z[4])) for z in rows),
       'gold_session_present':any(z[5] in c['answer_session_ids'] for z in rows)}
    return {'qid':c['question_id'],'type':c['question_type'],'mode':mode,'model':model,'selected':sel,'chunks':[{'ord':list(z[:3]),'sha':hexdigest(z[4])} for z in rows],'prompt_sha':h,'input_tokens':ln,'generated_ids':ids,'output':output,'metrics':m}
def check(rows,cases,packs,tok,model):
    assert len(rows)==len(cases)*4
    for i,c in enumerate(cases):
        for j,arm in enumerate(MODES):
            row=rows[4*i+j]; exp=expected(c,model,arm,packs[i][arm],row['generated_ids'],tok)
            assert row==exp, (i,arm,[k for k in row if row[k]!=exp.get(k)])
def audit(src,model135,model360,out):
    st=time.perf_counter()
    for r,p in [('X106-dev-001',model135),('X108-dev-001',model360)]:
        m=json.load((ROOT/'runs'/r/'assets.json').open())
        for k,v in m.items():assert (p/k).stat().st_size==v['bytes'] and sha(p/k)==v['sha256']
    tok=AutoTokenizer.from_pretrained(model135,local_files_only=True,trust_remote_code=False)
    cases=selected(src); assert len(cases)==18
    packs=[construct(c,tok) for c in cases]
    counts=defaultdict(Counter);hashes={};controls=[]
    for model in MODELS:
        fp=out/f'{model}.jsonl';rows=[json.loads(line) for line in fp.open()];check(rows,cases,packs,tok,model)
        hashes[fp.name]=sha(fp)
        for row in rows:
            m=row['metrics']
            for cat in ['all',row['type']]:
                a=counts[(model,row['mode'],cat)]
                a['n']+=1
                for k,v in m.items():a[k]+=int(v)
                a['correct_grounded']+=int(m['exact'] and m['grounded'])
                a['wrong_grounded']+=int(not m['exact'] and m['grounded'])
                a['wrong_nonabstain']+=int(not m['exact'] and not m['abstain'])
                a['input_tokens']+=row['input_tokens'];a['generated_tokens']+=len(row['generated_ids'])
        if model=='135M':
            for label in ('question','context','token','exact','grounding','missing'):
                bad=copy.deepcopy(rows)
                if label=='question':bad[0]['qid']='corrupt'
                elif label=='context':bad[0]['prompt_sha']='bad'
                elif label=='token':bad[0]['generated_ids'][0]=len(tok)
                elif label=='exact':bad[0]['metrics']['exact']=not bad[0]['metrics']['exact']
                elif label=='grounding':bad[0]['metrics']['grounded']=not bad[0]['metrics']['grounded']
                else:bad.pop()
                try:check(bad,cases,packs,tok,model)
                except AssertionError:controls.append(label)
                else:raise RuntimeError('invalid accepted '+label)
    gates={}
    for model in MODELS:
        o=counts[(model,'oracle','all')];r=counts[(model,'retrieved','all')]
        gates[model]={'oracle':o['exact']>=9,'retrieved':(r['exact']-o['exact'])/18>=-.1,
          'filter': ((r['wrong_nonabstain']-r['wrong_grounded'])/r['wrong_nonabstain']>=.5 and r['correct_grounded']/r['exact']>=.9) if r['wrong_nonabstain'] and r['exact'] else None}
    result={'decisions':144,'assets':14,'controls':controls,'receipt_hashes':hashes,'counts':{'|'.join(k):dict(v) for k,v in counts.items()},'gates':gates,'audit_s':time.perf_counter()-st}
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'gates':gates,'decisions':144,'controls':controls,'audit_s':result['audit_s']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('model135',type=Path);p.add_argument('model360',type=Path);p.add_argument('out',type=Path);a=p.parse_args();audit(a.source,a.model135,a.model360,a.out)
