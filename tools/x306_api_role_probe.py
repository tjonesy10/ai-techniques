"""Actual model comparison on matched X305 well-typed role swaps."""
import argparse,collections,hashlib,json,time
from pathlib import Path
from tools.api_bank_route_fixture import h,compact,PIN
from tools.x305_api_argument_support import parse,variants,digest,evaluate
from tools.x272_openbook_probe import run
SALT='x306-role-binding-v1:'
ROOT=Path(__file__).resolve().parents[1]

def prepare(source,out):
    dev,test,_=parse(source)
    archived={(r['key'],r['mutation']):r for r in map(json.loads,(ROOT/'runs/X305-heldout-001/rows.jsonl').read_text().splitlines())}
    original={h(r['file']+'|'+str(r['id'])):r for r in json.loads(source.read_text())}
    eligible=[];n_swap=0
    for case in test:
        alt=[(a,fields) for mode,a,fields in variants(case,dev) if mode=='swap']
        if not alt:continue
        n_swap+=1;swapped,fields=alt[0];key=case['key'];gold=case['args']
        old=archived[key,'gold'];other=archived[key,'swap']
        assert old['candidate_digest']==digest(gold) and other['candidate_digest']==digest(swapped)
        # Source schema definitions are shown only in enhanced context. No gold-specific cue.
        src=original[key];docs={a['name']:a for a in map(json.loads,src['instruction'].split('API descriptions:',1)[1].strip().splitlines())}
        d=docs[case['api']]
        desc=' '.join(f'{f}: {x["description"]}' for f,x in sorted(d['input_parameters'].items()))
        calltext={'gold':json.dumps(gold,sort_keys=True,ensure_ascii=False),'swap':json.dumps(swapped,sort_keys=True,ensure_ascii=False),'neither':'NEITHER call','both':'BOTH calls'}
        opts=sorted(calltext,key=lambda x:h(SALT+key+x))
        rows=[];prompts=[]
        for mode in ('direct','schema'):
            text='Choose which call best matches the requested action and assigns the values to the correct fields. API: '+case['api']+' '+compact(d['description'])+'. '
            if mode=='schema':text+='Field descriptions: '+compact(desc)+'. '
            text+='Dialogue: '+compact(src['input'])+' Options: '
            for order,choice in [('forward',opts),('reverse',opts[::-1])]:
                prompt=compact(text+' '.join(f'{l}) {calltext[c]}' for l,c in zip('ABCD',choice))+' Answer:')
                ident=key+'|'+mode+'|'+order
                rows.append(dict(key=ident,source_key=key,group=case['group'],mode=mode,order=order,choices=choice,
                                 expected='gold',prompt_sha256=h(prompt),prompt_bytes=len(prompt.encode()),
                                 gold_digest=digest(gold),swap_digest=digest(swapped),fields=fields))
                prompts.append(ident+'\t'+prompt)
        if max(r['prompt_bytes'] for r in rows)>1500:continue
        eligible.append((key,case,rows,prompts))
    assert n_swap==89 and len(eligible)>=24
    chosen=sorted(eligible,key=lambda a:h(SALT+a[0]))[:24]
    out.mkdir(parents=True,exist_ok=True)
    rows=[r for _,_,rs,_ in chosen for r in rs];prompts=[p for _,_,_,ps in chosen for p in ps]
    manifest=dict(source_sha256=PIN,swap_cases=n_swap,length_eligible=len(eligible),rows=rows)
    (out/'manifest.json').write_text(json.dumps(manifest,sort_keys=True,indent=2)+'\n')
    (out/'inputs.tsv').write_text('\n'.join(prompts)+'\n')
    print('24 groups',len(eligible),'structural eligible; max bytes',max(r['prompt_bytes'] for r in rows))
    return chosen,rows

def score(source,out,chosen,manifest):
    raw=(out/'dory1.tsv').read_text().splitlines()
    assert raw[0].startswith('LOAD\t')
    parsed={l.split('\t')[0]:l.split('\t')[1:] for l in raw[1:]};assert len(parsed)==96
    receipts=[];groups={}
    for r in manifest:
        n,raw,label,cpu,wall=parsed[r['key']]
        sel=r['choices'][ord(label)-65] if len(label)==1 and 'A'<=label<='D' else 'INVALID'
        row=dict(**r,selected=sel,tokens=int(n),cpu_s=float(cpu),wall_s=float(wall));receipts.append(row)
        groups.setdefault((r['source_key'],r['mode']),[]).append(row)
    assert len(groups)==48 and all(len(p)==2 and p[0]['choices']==p[1]['choices'][::-1] for p in groups.values())
    rows=[];det_cpu=0.
    # Compare to the frozen X305 anchored rule with independently timed evaluations.
    dev,_,_=parse(source)
    for key,case,_,_ in chosen:
        swap=next(a for mode,a,_ in variants(case,dev) if mode=='swap')
        t=time.process_time()
        good=evaluate(case,case['args'],'anchored_users');bad=evaluate(case,swap,'anchored_users')
        det_cpu+=time.process_time()-t
        anchor='gold' if good and not bad else 'swap' if bad and not good else None
        row={'key':key,'anchor':anchor,'anchor_gold':good,'anchor_swap':bad}
        for mode in ('direct','schema'):
            p=groups[key,mode];first=p[0]['selected']
            act=first if first in ('gold','swap') and p[1]['selected']==first else None
            row[mode]=act;row[mode+'_cpu_s']=sum(r['cpu_s'] for r in p);row[mode+'_wall_s']=sum(r['wall_s'] for r in p)
            row[mode+'_tokens']=sum(r['tokens'] for r in p)
        row['fallback']=anchor if anchor is not None else row['schema']
        rows.append(row)
    summary={}
    for mode in ('anchor','direct','schema','fallback'):
        correct=sum(r[mode]=='gold' for r in rows);wrong=sum(r[mode]=='swap' for r in rows)
        cpu=det_cpu if mode=='anchor' else sum(r[mode+'_cpu_s'] for r in rows) if mode!='fallback' else det_cpu+sum(r['schema_cpu_s'] for r in rows if r['anchor'] is None)
        summary[mode]=dict(correct=correct,wrong=wrong,held=len(rows)-correct-wrong,cpu_s=cpu,cpu_per_correct=cpu/correct if correct else None,
                           tokens=sum(r[mode+'_tokens'] for r in rows) if mode in ('direct','schema') else sum(r['schema_tokens'] for r in rows if r['anchor'] is None) if mode=='fallback' else 0)
    d,s,a,f=[summary[k] for k in ('direct','schema','anchor','fallback')]
    gates={'schema_vs_direct':dict(three_more=s['correct']>=d['correct']+3,no_more_wrong=s['wrong']<=d['wrong'],nonincrease_cpu_per_correct=bool(d['correct'] and s['correct']) and s['cpu_per_correct']<=d['cpu_per_correct']),
           'fallback':dict(preserve_anchor=f['correct']>=a['correct'],no_added_wrong=f['wrong']<=a['wrong'],eighteen_correct=f['correct']>=18,no_wrong=f['wrong']==0,cpu_budget=f['cpu_per_correct'] is not None and f['cpu_per_correct']<=60)}
    for name,values in [('rows.jsonl',receipts),('policy-rows.jsonl',rows)]:
        (out/name).write_text(''.join(json.dumps(x,sort_keys=True)+'\n' for x in values))
    result=dict(policies=summary,gates=gates,deterministic_cpu_s=det_cpu)
    (out/'report.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--workspace',type=Path);p.add_argument('--output',required=True,type=Path);p.add_argument('--prepare-only',action='store_true');a=p.parse_args()
    chosen,rows=prepare(a.source,a.output)
    if not a.prepare_only:
        assert a.workspace is not None
        assert (a.output/'manifest.json').read_bytes()==(ROOT/'benchmarks/api-bank-role-binding/manifest.json').read_bytes()
        assert run(a.workspace,a.output,'dory1')==0
        score(a.source,a.output,chosen,rows)
