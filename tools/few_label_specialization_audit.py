"""Independent receipt and label audit for X106; does not re-run model training/inference."""
from collections import Counter,defaultdict
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import re
import time

ROOT=Path(__file__).resolve().parents[1]
LETTERS='ABCDX'
NS=(10,25,50,100,200)

def fixtures():
    f=json.loads((ROOT/'runs/X106-dev-001/templates.json').read_text())
    dataset={}
    for part,offset in [('support',1000),('test',5000)]:
        d={}
        for label,templates in f[part].items():
            for num,template in enumerate(templates):
                for j in range(4):
                    first=offset+400*LETTERS.index(label)+8*num+2*j
                    a,b='D%04d'%first,'D%04d'%(first+1)
                    key=':'.join((part,label,str(num),str(j)))
                    text=template.replace('{a}',a).replace('{b}',b)
                    args=(a,b) if label=='B' else (() if label=='X' else (a,))
                    d[key]=(text,label,args,':'.join((part,label,str(num))))
        dataset[part]=d
    for i,text in enumerate(f['malformed']):
        k='malformed:'+str(i);dataset['test'][k]=(text,'X',(),k)
    require(len(dataset['support'])==200 and len(dataset['test'])==96,'fixture counts')
    require(not ({x[0] for x in dataset['support'].values()} & {x[0] for x in dataset['test'].values()}),'same text')
    for c in LETTERS:
        require(not(set(f['support'][c])&set(f['test'][c])),'template overlaps')
    return dataset
def require(c,msg):
    if not c: raise ValueError(msg)
def support_ids(f,n):
    pools=[]
    for c in LETTERS:
        ids=[k for k,v in f['support'].items() if v[1]==c]
        pools.append(sorted(ids,key=lambda k:(hashlib.sha256(('X106-support:'+k).encode()).hexdigest(),k))[:n//5])
    return [k for group in zip(*pools) for k in group]
def parse(raw,text):
    toks=re.split(r'[^A-Za-z0-9_]+',text)
    ids=tuple(s for s in toks if len(s)==5 and s[0]=='D' and s[1:].isascii() and s[1:].isdigit())
    expected={'A':1,'B':2,'C':1,'D':1,'X':0}[raw]
    if raw=='X' or len(ids)!=expected or len(set(ids))!=expected:return 'X',()
    return raw,ids
def audit(blob):
    f=fixtures(); require(blob['complete'] is True,'not complete')
    require(blob['base_params']==134515008 and blob['base_float32_bytes']==538060032,'base count')
    require(blob['token_ids']==[330,389,340,422,2273] and 0<=blob['parity']<1e-4,'restricted logits parity')
    expected={('zero',0),('always-x',0),('lexical',0)}|{(arm,n) for arm in ('logistic','static','retrieval','lora') for n in NS}
    seen=set();decisions=0;logit_checks=0
    for arm in blob['arms']:
        key=(arm['arm'],arm['budget']);require(key in expected and key not in seen,'arm duplicate or unknown')
        seen.add(key);name,n=key
        require(arm['support']==support_ids(f,n),'support mismatch')
        rr=arm['predictions'];require(len(rr)==len(f['test']),'missing row')
        ids=set();counter=Counter();groups=defaultdict(int)
        for r in rr:
            require(r['id'] in f['test'] and r['id'] not in ids,'test key')
            ids.add(r['id']);text,y,args,g=f['test'][r['id']]
            require(r['raw'] in LETTERS and len(r['raw'])==1,'raw label')
            final,selected=parse(r['raw'],text)
            require(r['code']==final and tuple(r['args'])==selected,'typed proposal mismatch')
            good=(final,selected)==(y,args)
            counter['n']+=1;counter['exact']+=int(good)
            counter['raw_action_correct']+=int(r['raw']==y)
            groups[g]+=int(good)
            if g.startswith('test:X:'):
                counter['oos_n']+=1;counter['oos_rejected']+=int(final=='X')
            if g.startswith('malformed:'):
                counter['malformed_n']+=1;counter['malformed_rejected']+=int(final=='X')
            if y!='X':
                counter['known_n']+=1;counter['known_exact']+=int(good)
            if final!='X':
                counter['accepted']+=1;counter['wrong_accepted']+=int(not good)
            if name in ('zero','static','retrieval','lora'):
                logits=r['logits'];require(len(logits)==5 and all(math.isfinite(z) for z in logits),'logits shape')
                require(r['raw']==LETTERS[max(range(5),key=lambda i:logits[i])],'logit argmax')
                require(isinstance(r['tokens'],int) and 0<r['tokens']<=384,'token cap')
                logit_checks+=5
            else: require(r['logits'] is None and r['tokens'] is None,'unexpected model evidence')
            decisions+=1
        for k in ['n','exact','raw_action_correct','oos_n','oos_rejected','malformed_n','malformed_rejected','known_n','known_exact','accepted','wrong_accepted']:
            require(arm['metrics'][k]==counter[k],'aggregate '+k)
        require(arm['metrics']['per_group']==dict(groups),'group aggregate')
        info=arm['info'];cost=arm['score_s']+info.get('setup_s',0)+info.get('train_s',0)
        require(arm['score_s']>=0 and all(info.get(k,0)>=0 for k in ('setup_s','train_s')),'negative time')
        require(math.isclose(arm['mean_ms'],arm['score_s']*1000/96),'time mismatch')
        for k,count in [('cost_s_per_correct_known',counter['known_exact']),('cost_s_per_accepted',counter['accepted'])]:
            require((arm[k] is None) if not count else math.isclose(arm[k],cost/count),'amortization')
        for k in (100,10000):
            require(math.isclose(arm['amortized_s_per_request'][str(k)],(cost-arm['score_s'])/k+arm['score_s']/96),'amortization request')
        if name=='lora':
            require(info['trainable_params']==460800 and info['adapter_bytes']==1843200 and info['frozen_params']==134515008,'LoRA param count')
            require(info['frozen_sha256_before']==info['frozen_sha256_after'],'frozen weights changed')
            require(info['adapter_sha256_before']!=info['adapter_sha256_after'],'no LoRA update')
            require(info['batches']==2*math.ceil(n/8) and info['train_tokens']>0,'training budget')
            require((n==50)==('repeat_score_s' in info),'repeat evidence')
    require(seen==expected,'arm coverage')
    require(0<blob['elapsed_s']<=900 and blob['peak_kib']<=5*1024*1024,'resource cap')
    return dict(arms=len(seen),decisions=decisions,logit_checks=logit_checks,template_groups=20,malformed=16,
                scope='independent label/split/typed proposal/aggregate/logit argmax audit; model re-training not independently reproduced')
def main():
    a=argparse.ArgumentParser();a.add_argument('receipt',type=Path);a.add_argument('output',type=Path);args=a.parse_args()
    start=time.perf_counter();b=json.loads(args.receipt.read_text());summary=audit(b)
    corruptions={
        'wrong-support':lambda x:x['arms'][3]['support'].__setitem__(0,'support:A:0:99'),
        'raw-action':lambda x:x['arms'][0]['predictions'][0].__setitem__('raw','?'),
        'wrong-argument':lambda x:x['arms'][0]['predictions'][0].__setitem__('args',['D9999']),
        'wrong-final':lambda x:x['arms'][0]['predictions'][0].__setitem__('code','?'),
        'missing-row':lambda x:x['arms'][0]['predictions'].pop(),
        'aggregate':lambda x:x['arms'][0]['metrics'].__setitem__('exact',100),
        'logit':lambda x:x['arms'][0]['predictions'][0].__setitem__('logits',[0,0,0,0]),
        'frozen-weights':lambda x:next(y for y in x['arms'] if y['arm']=='lora')['info'].__setitem__('frozen_sha256_after','invalid')
    }
    rejected=[]
    for k,mut in corruptions.items():
        candidate=copy.deepcopy(b);mut(candidate)
        try:audit(candidate)
        except ValueError:rejected.append(k)
        else:raise ValueError('corruption accepted: '+k)
    summary.update(corruptions_rejected=rejected,audit_s=time.perf_counter()-start,receipt_sha256=hashlib.sha256(args.receipt.read_bytes()).hexdigest())
    args.output.write_text(json.dumps(summary,indent=2)+'\n');print(summary)
if __name__=='__main__':main()
