"""Source, prompt and score audit for X142; no model forwards."""
import argparse,copy,hashlib,json,math,re
from collections import Counter
from pathlib import Path
from transformers import AutoTokenizer

def get(path): return json.loads(path.read_text())
def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def h(s): return hashlib.sha256(s.encode()).hexdigest()
def jsonl(path): return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]
def source(assets,previous,split):
    ids=set();cal=set()
    for p,n in zip(previous,[136,137,138,139]):
        assert digest(p)==get(Path(f'runs/X{n}-heldout-001/summary.json'))['receipt_sha256']
        body=get(p)
        rows=body['methods']['lexical']['ranked'] if n==136 else body['rows']
        ids.update(r['id'] for r in rows)
        if n==136: cal={r['id'] for r in rows if r['split']=='calibration'}
    for name in ('multiple.json','answers.json','irrelevance.json'):
        assert digest(assets/name)==get(Path('runs/X136-heldout-001/assets.json'))[name]['sha256']
    truth={row['id']:row['ground_truth'] for row in jsonl(assets/'answers.json')}
    out={};counts={}
    for category,filename,minimum in [('relevant','multiple.json',2),('irrelevant','irrelevance.json',1)]:
        buckets={'dev':{},'test':{}}
        for row in jsonl(assets/filename):
            fs=row['function'];q=row['question']
            if not minimum<=len(fs)<=5 or len(q)!=1 or len(q[0])!=1: continue
            item=q[0][0]
            if item.get('role')!='user' or not isinstance(item.get('content'),str):continue
            if not all(isinstance(f.get('name'),str) and f['name'] and isinstance(f.get('description'),str) and isinstance(f.get('parameters'),dict) for f in fs):continue
            names=[f['name'] for f in fs]
            if len(set(names))!=len(names):continue
            gold=None
            if category=='relevant':
                g=truth.get(row['id'],[])
                if len(g)!=1 or len(g[0])!=1:continue
                gold=list(g[0])[0]
                if gold not in names:continue
            key=row['id']
            dest='dev' if key in cal else 'test' if key not in ids else None
            if dest: buckets[dest][key]=(category,item['content'],fs,gold)
        for d,b in buckets.items():counts[category+'_'+d]=len(b)
        b=buckets[split]
        keys=sorted(b,key=lambda k:h('X142'+split+':'+k))[:24 if split=='dev' else 48]
        out.update({k:b[k] for k in keys})
    return out,counts

def lexical(text,fs):
    def vector(s):return Counter(re.findall('[a-z0-9]+',s.lower()))
    q=vector(' '.join(text.split()[:48]))
    def cosine(f):
        name=re.sub(r'[^\w]+|_',' ',re.sub(r'([a-z0-9])([A-Z])',r'\1 \2',f['name']))
        d=vector(name+' '+' '.join(f['description'].split()[:16]))
        mag=(sum(x*x for x in q.values())*sum(x*x for x in d.values()))**.5
        return sum(q[k]*d[k] for k in q)/mag if mag else 0
    best=max(fs,key=cosine)
    return best['name'] if cosine(best)>0 else None

def audit(body,cases,counts,tok,split,selection,modelsha):
    variants=[0,1,2,3] if split=='dev' else sorted({0,selection['winner']})
    assert body['variants']==variants and body['counts']==counts and body['model_sha256']==modelsha
    ids={c:tok.encode(' '+c,add_special_tokens=False)[0] for c in 'ABCDEN'}
    assert all(tok.encode(' '+c,add_special_tokens=False)==[v] for c,v in ids.items()) and len(set(ids.values()))==6 and body['token_ids']==ids
    rows=body['rows'];assert [r['id'] for r in rows]==list(cases);metrics={}
    keys='forward_correct reverse_correct both_correct flips held_orders relevant_n irrelevant_n relevant_both_correct irrelevant_both_correct agreed_drafts agreed_correct agreed_wrong irrelevant_drafts agreed_n agreement_held'.split()
    lex=Counter()
    for r in rows:
        cohort,query,fs,gold=cases[r['id']]
        l=lexical(query,fs);assert r['lexical']==l and r['target']==gold and r['cohort']==cohort and r['truncated']==(len(query.split())>48)
        lex['correct']+=l==gold
        if cohort=='relevant':lex['relevant_correct']+=l==gold
        else:lex['irrelevant_reject']+=l is None
        assert set(r['variants'])==set(map(str,variants))
    for v in variants:
        c=Counter({k:0 for k in keys});tokens=0
        instruction=['Select the tool that best matches the request. Return only one choice letter.','Choose a tool only if its stated purpose directly serves the request. If none applies, select N. Return only one choice letter.','Choose a tool only if its stated purpose directly serves the request. If none applies, select N. Return only one choice letter.','Match the user goal to a tool purpose. If no tool matches, choose N. Return a single letter.'][v]
        for r in rows:
            cohort,query,fs,gold=cases[r['id']];pred=[];held=[]
            assert set(r['variants'][str(v)])=={'0','1'}
            for order in (0,1):
                tools=fs[::-1] if order else fs
                labels=list('ABCDE'[:len(tools)]+'N');names=[f['name'] for f in tools]+[None]
                options=[]
                for lab,f in zip(labels,tools):
                    desc=' '.join(f['description'].split()[:(8 if v==3 else 16)])
                    arg=f['parameters'].get('properties',{})
                    suffix='; arguments: '+', '.join(list(arg)[:6] if isinstance(arg,dict) else []) if v==2 else ''
                    options.append(lab+'. '+f['name']+': '+desc+suffix)
                content=instruction+'\nRequest: '+' '.join(query.split()[:48])+'\nOptions:\n'+'\n'.join(options+['N. No applicable tool'])
                p=tok.apply_chat_template([{'role':'user','content':content}],tokenize=False,add_generation_prompt=True)+'Choice:'
                n=len(tok.encode(p,add_special_tokens=False));a=r['variants'][str(v)][str(order)]
                assert a['prompt_hash']==h(p) and a['tokens']==n and a['labels']==labels and a['names']==names and a['held']==(n>512)
                if n>512:assert a['logits'] is None and a['choice'] is None;chosen=None
                else:
                    logits=a['logits'];assert len(logits)==len(names) and all(math.isfinite(x) for x in logits)
                    chosen=names[logits.index(max(logits))];assert a['choice']==chosen;tokens+=n
                pred.append(chosen);held.append(n>512)
            correct=[not x and p==gold for p,x in zip(pred,held)]
            c['forward_correct']+=correct[0];c['reverse_correct']+=correct[1];c['both_correct']+=all(correct);c['flips']+=not any(held) and pred[0]!=pred[1];c['held_orders']+=sum(held)
            c[cohort+'_n']+=1;c[cohort+'_both_correct']+=all(correct)
            if any(held) or pred[0]!=pred[1]:c['agreement_held']+=1
            elif pred[0] is None:c['agreed_n']+=1
            else:
                c['agreed_drafts']+=1;c['agreed_correct']+=pred[0]==gold;c['agreed_wrong']+=pred[0]!=gold;c['irrelevant_drafts']+=gold is None
        m=dict(c,tokens=tokens,agreement_precision=c['agreed_correct']/c['agreed_drafts'] if c['agreed_drafts'] else None,agreement_coverage=c['agreed_correct']/c['relevant_n'],agreement_irrelevance_rejection=1-c['irrelevant_drafts']/c['irrelevant_n'])
        assert m==body['metrics'][str(v)];metrics[str(v)]=m
    assert dict(lex)==body['lexical']
    if split=='dev':
        winner=sorted(variants,key=lambda v:(-metrics[str(v)]['both_correct'],-metrics[str(v)]['irrelevant_both_correct'],metrics[str(v)]['tokens'],v))[0]
        assert body['winner']==winner
    else:
        winner=selection['winner'];assert body['winner']==winner
        w,b=metrics[str(winner)],metrics['0']
        g={'improvement':w['both_correct']-b['both_correct']>=10,'irrelevance':w['irrelevant_both_correct']>=.9*w['irrelevant_n'],'relevant':w['relevant_both_correct']>=.7*w['relevant_n'],'agreement':w['agreement_precision'] is not None and w['agreement_precision']>=.9 and w['agreement_coverage']>=.5 and w['agreement_irrelevance_rejection']>=.9}
        assert g==body['gates']

def main(a):
    prev=[a.x136,a.x137,a.x138,a.x139];cases,counts=source(a.assets,prev,a.split)
    manifest=get(Path('runs/X106-dev-001/assets.json'))
    for name,item in manifest.items():assert digest(a.model/name)==item['sha256']
    tok=AutoTokenizer.from_pretrained(a.model,local_files_only=True,trust_remote_code=False)
    selection=get(a.selection) if a.split=='test' else None
    if selection:assert selection['development_receipt_sha256']==digest(Path('/tmp/x142-dev/receipt.json'))
    body=get(a.receipt);args=(cases,counts,tok,a.split,selection,manifest['model.safetensors']['sha256'])
    audit(body,*args)
    def corrupted(mut):
        b=copy.deepcopy(body);mut(b)
        try:audit(b,*args)
        except (AssertionError,KeyError,IndexError):return
        raise AssertionError('corruption accepted')
    first=str(body['variants'][0]);p=lambda b:b['rows'][0]['variants'][first]['0']
    usable=next((i,v,o) for i,r in enumerate(body['rows']) for v,orders in r['variants'].items() for o,x in orders.items() if not x['held'])
    def badlogit(b):
        i,v,o=usable;x=b['rows'][i]['variants'][v][o];j=(x['logits'].index(max(x['logits']))+1)%len(x['logits']);x['logits'][j]=max(x['logits'])+10
    for mut in [lambda b:b['rows'][0].update(id='invalid'),lambda b:p(b).update(prompt_hash='bad'),lambda b:p(b)['names'].reverse(),badlogit,lambda b:b['metrics'][first].update(both_correct=-1),lambda b:b.update(winner=-1)]:corrupted(mut)
    print(json.dumps({'rows':len(cases),'variants':len(body['variants']),'prompt_receipts':len(cases)*2*len(body['variants']),'corruptions_rejected':6,'receipt_sha256':digest(a.receipt)}))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('assets','x136','x137','x138','x139','model'):p.add_argument(k,type=Path)
    p.add_argument('split',choices=['dev','test']);p.add_argument('selection',type=Path);p.add_argument('receipt',type=Path)
    main(p.parse_args())
