"""Independent stdlib audit of X108 template split, sampled prefixes and token outcomes."""
import argparse,copy,hashlib,json,math,random,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];CODES='ABCDEFGHS'
def need(v,msg):
    if not v:raise ValueError(msg)
def fixtures():
    f=json.loads((ROOT/'runs/X108-dev-001/templates.json').read_text())
    pairs=sorted([a+b for a in CODES[:8] for b in CODES[:8]],key=lambda p:(hashlib.sha256(('X108-pair:'+p).encode()).hexdigest(),p))
    dataset={}
    for split,ps in [('support',pairs[:40]),('test',pairs[40:])]:
        rr=[]
        for p in ps:
            for i,t in enumerate(f['templates'][split]):
                d=f['descriptions'][split]
                rr.append((f'{split}:{p}:{i}',p,t.replace('{a}',d[p[0]]).replace('{b}',d[p[1]])))
        dataset[split]=rr
    need(len(dataset['support'])==80 and len(dataset['test'])==72,'split counts')
    need(not(set(x[1] for x in dataset['support'])&set(x[1] for x in dataset['test'])),'group overlap')
    return dataset
def logits_ok(q,pos):return len(q)==(9 if pos==2 else 8) and all(math.isfinite(x) for x in q)
def pick(q,u):
    w=[math.exp(v-max(q)) for v in q];s=math.fsum(w)
    return next((CODES[i] for i in range(len(w)) if u<math.fsum(w[:i+1])/s),CODES[len(w)-1])
def audit(blob):
    fixture=fixtures();support,test=fixture['support'],fixture['test']
    need(blob['token_ids']==[330,389,340,422,414,426,452,407,334],'token IDs')
    need(0<=blob['parity_student']<.0001 and 0<=blob['parity_teacher']<.0001,'full head parity')
    need(0<blob['elapsed_s']<=900 and blob['peak_kib']<=6*1024*1024,'resource cap')
    logit_fields=0;student_prefixes=[];need(len(blob['student_roll'])==80,'student collection count')
    for i,(r,(key,pair,text)) in enumerate(zip(blob['student_roll'],support,strict=True)):
        need(r['id']==key and len(r['logits'])==2 and len(r['tokens'])==2,'student support key')
        rng=random.Random(108000+i);pred=''
        for j,q in enumerate(r['logits']):
            need(logits_ok(q,j),'sample logits');need(0<r['tokens'][j]<=384,'sample tokens')
            pred+=pick(q,rng.random());logit_fields+=len(q)
        need(pred==r['prefix'],'student sampled prefix')
        student_prefixes.append(pred)
    teacher_tokens={};count=0
    for mode in ('off','on'):
        cs=blob[mode+'_contexts'];labels=blob[mode+'_teacher']
        need(len(cs)==len(labels)==240,'teacher context budget')
        ct=0
        for i,((key,pair,text),on) in enumerate(zip(support,student_prefixes,strict=True)):
            src=pair if mode=='off' else on
            for pos in range(3):
                n=i*3+pos;c=cs[n];l=labels[n]
                expected=dict(id=key,text=text,position=pos,prefix=src[:pos],target=(pair+'S')[pos])
                need(c==expected,'teacher prefix context provenance')
                need((l['id'],l['position'],l['prefix'])==(key,pos,src[:pos]),'teacher distribution context')
                need(logits_ok(l['logits'],pos),'teacher logits')
                need(0<l['tokens']<=384,'teacher prompt tokens')
                ct+=l['tokens'];logit_fields+=len(l['logits']);count+=1
        teacher_tokens[mode]=ct
    need(set(blob['arms'])=={'student','teacher','direct-gold','direct-on','teacher-off','teacher-on'},'arms')
    test_count=0;train_contexts=0
    for name,arm in blob['arms'].items():
        preds=arm['predictions'];need(len(preds)==72,'test count')
        metrics=dict(n=0,first=0,second=0,pair=0,stop=0,strict=0)
        for r,(key,pair,text) in zip(preds,test,strict=True):
            need(r['id']==key and len(r['logits'])==len(r['tokens'])==3,'test key/length')
            prefix=''
            for j,q in enumerate(r['logits']):
                need(logits_ok(q,j),'test logits');need(0<r['tokens'][j]<=384,'test tokens')
                prefix+=CODES[q.index(max(q))];logit_fields+=len(q)
            need(prefix==r['prefix'],'test sequence')
            metrics['n']+=1;metrics['first']+=int(prefix[0]==pair[0]);metrics['second']+=int(prefix[1]==pair[1])
            metrics['pair']+=int(prefix[:2]==pair);metrics['stop']+=int(prefix[2]=='S');metrics['strict']+=int(prefix==pair+'S')
            test_count+=1
        need(metrics==arm['metrics'],'test aggregate')
        info=arm['info'];need(arm['score_s']>=0 and info['setup_s']>=0,'cost')
        if name.startswith(('teacher-','direct-')):
            need(info['batches']==60 and info['train_tokens']>0,'train budget')
            need(info['trainable_params']==460800 and info['adapter_bytes']==1843200,'adapter count')
            need(info['frozen_before']==info['frozen_after'] and info['adapter_before']!=info['adapter_after'],'parameter digests')
            need(info['teacher_contexts']==(240 if name.startswith('teacher-') else 0),'teacher allocation')
            need(info['teacher_prefix_s']==(blob['teacher_off_s'] if name=='teacher-off' else blob['teacher_on_s'] if name=='teacher-on' else 0),'teacher cost accounting')
            need(info['student_collection_s']==(blob['student_collection_s'] if name.endswith('-on') else 0),'student collection cost')
            need(info['teacher_setup_s']==(blob['teacher_setup_s'] if name.startswith('teacher-') else 0),'teacher setup cost')
            need(info['train_s']>=0 and math.isfinite(info['repeat_logit_max_abs']) and info['repeat_logit_max_abs']>=0,'train/repeat resource')
            train_contexts+=240
    return dict(test_decisions=test_count,teacher_contexts=count,logical_train_contexts=train_contexts,
                student_sampled_requests=80,logit_values=logit_fields,teacher_prompt_tokens=teacher_tokens,
                scope='independent split, teacher/student prefix provenance, logits dimensions, sampling and strict action/stop score; not independent neural training')
def main():
    p=argparse.ArgumentParser();p.add_argument('receipt',type=Path);p.add_argument('output',type=Path);z=p.parse_args()
    st=time.perf_counter();x=json.loads(z.receipt.read_text());res=audit(x)
    controls={
        'sample':lambda a:a['student_roll'][0].__setitem__('prefix','ZZ'),
        'teacher-context':lambda a:a['on_teacher'][1].__setitem__('prefix','ZZ'),
        'sequence':lambda a:a['arms']['student']['predictions'][0].__setitem__('prefix','ZZS'),
        'stop':lambda a:a['arms']['teacher']['metrics'].__setitem__('stop',999),
        'support':lambda a:a['off_contexts'][0].__setitem__('id','support:ZZ:0'),
        'nonfinite-logit':lambda a:a['off_teacher'][0]['logits'].__setitem__(0,float('nan')),
        'missing':lambda a:a['arms']['teacher-on']['predictions'].pop(),
        'metric':lambda a:a['arms']['teacher-off']['metrics'].__setitem__('strict',999)
    }
    rejected=[]
    for k,fn in controls.items():
        b=copy.deepcopy(x);fn(b)
        try:audit(b)
        except ValueError:rejected.append(k)
        else:raise ValueError('corruption accepted '+k)
    res.update(audit_s=time.perf_counter()-st,rejected=rejected,receipt_sha256=hashlib.sha256(z.receipt.read_bytes()).hexdigest())
    z.output.write_text(json.dumps(res,indent=2)+'\n');print(res)
if __name__=='__main__':main()
