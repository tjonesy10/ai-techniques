"""Reconstruct exact source membership, decision arithmetic and replay invariants."""
import argparse, hashlib, json, math, re, unicodedata
from pathlib import Path
from collections import defaultdict
C=['AddToPlaylist','BookRestaurant','GetWeather','PlayMusic','RateBook','SearchCreativeWork','SearchScreeningEvent']
O=['freeze_account','pin_change','bill_balance','report_fraud','order_checks']
def normalized(t): return ' '.join(unicodedata.normalize('NFKC',t).casefold().split())
def digest(t):return hashlib.sha256(t.encode()).hexdigest()
def pin(p,expected):
    raw=p.read_bytes()
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==expected
    return raw
def source(root):
    by_text=defaultdict(list)
    pins=re.findall(r'^- `([^`]+)`: `([0-9a-f]{40})`$',(Path(__file__).resolve().parents[1]/'docs/compact-intent-qualification-protocol.md').read_text(),re.M)
    for p,h in pins:
        raw=pin(root/p,h)
        if p=='LICENSE':continue
        label=p.split('/')[1];part=Path(p).stem.split('_')[0]
        for idx,record in enumerate(json.loads(raw)[label]):
            text=''.join(x['text'] for x in record['data'])
            by_text[normalized(text)].append((part,label,idx,text))
    flat=[v[0] for v in by_text.values() if len({(s,l) for s,l,_,_ in v})==1]
    train=[];test=[]
    def row(r):
        s,l,i,t=r;return dict(split=s,label=l,index=i,text=t,id=digest(normalized(t)))
    for label in C:
        a=sorted([r for r in flat if r[:2]==('train',label)],key=lambda r:digest('X556|train|'+normalized(r[3])))[:20]
        train.extend(map(row,a))
        b=sorted([r for r in flat if r[:2]==('validate',label)],key=lambda r:digest('X556|validate|'+normalized(r[3])))[40:]
        test.extend(map(row,sorted(b,key=lambda r:digest('X557|'+normalized(r[3])))[:50]))
    raw=pin(root/'clinc.json','7a7b26c5f2dfbbf213f3e67d2dd0727e1af545aa')
    pin(root/'clinc-license','1a16e05564d2aaa880bbe9e506a0a0226d8742cc')
    ext=defaultdict(list)
    for i,(text,label) in enumerate(json.loads(raw)['test']):
        if label in O and normalized(text) not in by_text:ext[normalized(text)].append(('clinc',label,i,text))
    for label in O:
        eligible=[v[0] for v in ext.values() if {r[1] for r in v}=={label}]
        test.extend(map(row,sorted(eligible,key=lambda r:digest('X557|'+normalized(r[3])))[:10]))
    return train,test
def top(s):
    assert len(s)==7 and all(math.isfinite(v) for v in s)
    best=max(range(7),key=lambda j:(s[j],-j))
    second=max([j for j in range(7) if j!=best],key=lambda j:(s[j],-j))
    return best,s[best]-s[second]
def neural(logits):
    assert len(logits)==7 and all(len(row)==3 and all(math.isfinite(v) for v in row) for row in logits)
    s=[r[1]-max(r[0],r[2]) for r in logits]
    best,gap=top(s)
    return best if s[best]>=0 and gap>=1 else None,best
def verify(record,threshold):
    best,gap=top(record['lex_scores'])
    route=gap<threshold
    gate,ungated=neural(record['full_logits'])
    assert ('routed_logits' in record)==route
    return dict(lexical=best,route=route,selective=None if route else best,
                cascade=neural(record['routed_logits'])[0] if route else best,full=gate,ungated=ungated)
def check(root,a,b):
    train,test=source(root)
    assert (len(train),len(test))==(140,400) and len({r['id'] for r in train+test})==540
    stats=[];mutants=0;delta=0
    arms=['lexical','selective','cascade','full','ungated']
    for run in (a,b):
        assert run['train']==train and len(run['rows'])==len(test)
        assert len(run['oof'])==140
        threshold=sorted(top(s)[1] for s in run['oof'])[27]
        assert threshold==run['threshold']
        m={k:dict(correct=0,wrong=0,held=0,oos_wrong=0,oos_held=0) for k in arms}
        routed=0;recoveries=0;regressions=0;corrections=0
        for r,expected in zip(run['rows'],test):
            assert {k:r[k] for k in expected}==expected
            results=verify(r,threshold)
            assert all(r[k]==v for k,v in results.items())
            routed+=r['route']
            for k in arms:
                # Corrupt every claimed disposition, then independently compare with expected.
                for wrong in [None,*range(7)]:
                    if wrong!=results[k]:
                        corrupt=dict(r,**{k:wrong})
                        assert corrupt[k]!=verify(corrupt,threshold)[k]
                        mutants+=1
                val=r[k]
                if r['split']=='clinc':m[k]['oos_held' if val is None else 'oos_wrong']+=1
                else:m[k]['held' if val is None else 'correct' if C[val]==r['label'] else 'wrong']+=1
            if r['split']!='clinc':
                gold=C.index(r['label'])
                recoveries+=r['selective'] is None and r['cascade']==gold
                regressions+=r['lexical']==gold and r['cascade']!=gold
                corrections+=r['lexical']!=gold and r['cascade']==gold
        assert run['forwards']==[7*routed,2800]
        t=run['timing']
        cost={'lexical':t['source_cpu']+t['lexical_cpu'],'selective':t['source_cpu']+t['lexical_cpu'],'cascade':t['source_cpu']+t['lexical_cpu']+t['model_cpu']+t['route_cpu'],'full':t['source_cpu']+t['model_cpu']+t['full_cpu']}
        cp={k:cost[k]/m[k]['correct'] if m[k]['correct'] else None for k in cost}
        gates=[m['cascade']['correct']>=m['lexical']['correct'],
               m['cascade']['correct']-m['selective']['correct']>=3,
               m['cascade']['oos_wrong']<=m['selective']['oos_wrong'],
               m['cascade']['wrong']<=m['selective']['wrong']+2,
               cp['cascade'] is not None and cp['cascade']<=2*cp['lexical']]
        stats.append(dict(metrics=m,routed=routed,recoveries=recoveries,regressions=regressions,corrections=corrections,cpu_per_correct=cp,timing=t,threshold=threshold,adoption_gates=gates))
    assert a['threshold']==b['threshold'] and stats[0]['metrics']==stats[1]['metrics']
    for x,y in zip(a['rows'],b['rows']):
        assert all(x[k]==y[k] for k in arms+['route','id'])
        for k in ('full_logits','routed_logits'):
            if k in x:
                delta=max(delta,max(abs(u-v) for p,q in zip(x[k],y[k]) for u,v in zip(p,q)))
        delta=max(delta,max(abs(u-v) for u,v in zip(x['lex_scores'],y['lex_scores'])))
    assert delta<=1e-5
    return dict(integrity_gates=[True]*6,mutants=mutants,max_score_delta=delta,replays=stats)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);p.add_argument('a',type=Path);p.add_argument('b',type=Path);a=p.parse_args()
    print(json.dumps(check(a.root,json.loads(a.a.read_text()),json.loads(a.b.read_text())),indent=2))
