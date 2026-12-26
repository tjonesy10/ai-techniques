"""Independent source-annotation and response reconstruction for X291."""
import argparse,hashlib,json,random,re
from pathlib import Path

SERVICES=('Flights_4','RentalCars_3','Restaurants_2','Hotels_4')
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def reference(source):
    def read(name,sha):
        b=(source/name).read_bytes();assert hashlib.sha256(b).hexdigest()==sha;return json.loads(b)
    schemas={s['service_name']:s for s in read('schema.json','0b4af32e01695aec4788681fe6b22fb7ee908907269f5ac7167d01f4c4132bcb')}
    sources=[('dialogues_001.json','1fa13b0fe607100bc66ed15e0490df9c52a2cec087ca9733e0f506755eef0ada'),('dialogues_002.json','b3b2a2596fad9146e96e4e1aa288f975332e2c7a3153bb2379d75e8d71c35a20'),('dialogues_003.json','b595a04f7848aed76d11e82250089023e42a6e5ce047c78b8ddd0f4856dcbecb')]
    result={};dialogues=set()
    for filename,sha in sources:
        for d in read(filename,sha):
            did=d['dialogue_id'];assert did not in dialogues;dialogues.add(did);turns=d['turns']
            for i,t in enumerate(turns):
                if i==0 or t['speaker']!='USER' or len(t['frames'])!=1:continue
                f=t['frames'][0];s=f['service'];st=f['state']['slot_values'];prev={}
                if s not in SERVICES or len(f['slots'])!=1:continue
                # Find last user state of this service by independent backward scan.
                for previous in reversed(turns[:i]):
                    if previous['speaker']!='USER':continue
                    found=[x['state']['slot_values'] for x in previous['frames'] if x['service']==s]
                    if found:prev=found[-1];break
                changed=set(k for k in st if k not in prev or st[k]!=prev[k])
                if len(changed)!=1 or not set(prev)<=set(st):continue
                gold=next(iter(changed));a=f['slots'][0];span=t['utterance'][a['start']:a['exclusive_end']]
                if a['slot']!=gold or span.casefold() not in {x.casefold() for x in st[gold]}:continue
                schema=schemas[s];slot={x['name']:x for x in schema['slots']}
                intents={x['name']:x for x in schema['intents']};intent=f['state']['active_intent']
                if intent not in intents:continue
                it=intents[intent];fields=set(it['required_slots'])|set(it['optional_slots'])
                if gold not in fields:continue
                same=[x for x in fields if slot[x]['is_categorical']==slot[gold]['is_categorical']]
                if len(same)<4:continue
                key=f'{did}|{i}';aoptions=[gold]+sorted(set(same)-{gold},key=lambda x:h(f'x291-slot-option:{key}|{x}'))[:3]
                random.Random(int(h(f'x291-slot-order:{key}')[:16],16)).shuffle(aoptions)
                assert turns[i-1]['speaker']=='SYSTEM'
                result[key]=dict(key=key,dialogue=did,service=s,intent=intent,gold=gold,source_file=filename,span=span,span_start=a['start'],span_end=a['exclusive_end'],target=t['utterance'],history=turns[i-1]['utterance'],choices=aoptions,descriptions={x:slot[x]['description'] for x in aoptions})
    assert len(result)==169
    return result

def lexical(r,arm):
    stop=set('a an the of in on for to at with is are you your i me my it and or this that do does can could would like want please what which how be have has'.split())
    def words(t):return set(re.findall('[a-z0-9]+',re.sub(r'([a-z])([A-Z])',r'\1 \2',t).lower()))-stop
    context=words(r['target'])
    if arm=='history':context|=words(r['history'])
    scores={s:len(context&words(s+' '+r['descriptions'][s])) for s in r['choices']}
    return sorted(scores,key=lambda k:(-scores[k],k))[0]

def audit(source,out):
    cases=reference(source);selected=[]
    for s in SERVICES:
        seen=set()
        for k in sorted((k for k,r in cases.items() if r['service']==s),key=lambda k:h('x291-slot-case:'+k)):
            if cases[k]['dialogue'] in seen:continue
            selected.append(k);seen.add(cases[k]['dialogue'])
            if len(seen)==4:break
        assert len(seen)==4
    m=json.loads((out/'manifest.json').read_text());assert m['selection']==selected
    census={r['key']:r for r in m['census']};assert len(census)==len(m['census'])==len(cases)
    for k,r in cases.items():
        assert census[k]==dict(key=k,gold=r['gold'],service=r['service'],target=lexical(r,'target'),history=lexical(r,'history'))
    rows={r['key']:r for r in m['rows']};inputs=dict(l.split('\t',1) for l in (out/'inputs.tsv').read_text().splitlines())
    assert len(rows)==len(m['rows'])==len(inputs)==64 and set(rows)==set(inputs)
    for k in selected:
        r=cases[k]
        for arm in ('target','history'):
            for order in ('original','reverse'):
                opts=r['choices'] if order=='original' else list(reversed(r['choices']));key=f'{k}|{arm}|{order}';x=rows[key]
                assert (x['case'],x['gold'],x['service'],x['choices'],x['arm'],x['order'],x['source_file'],x['span_start'],x['span_end'],x['span_sha256'])==(k,r['gold'],r['service'],opts,arm,order,r['source_file'],r['span_start'],r['span_end'],h(r['span']))
                s=f"Route the given exact user text span to one memory field. Service: {r['service']}. Intent: {r['intent']}. "
                if arm=='history':s+='Previous assistant: '+' '.join(r['history'].split())+'. '
                s+='Current user: '+' '.join(r['target'].split())+'. Source span: '+' '.join(r['span'].split())+'. Options: '+ ' '.join('{}{}) {}: {}'.format('',letter,slot,' '.join(r['descriptions'][slot].split())) for letter,slot in zip('ABCD',opts))+' Return one letter. Answer:'
                assert s==inputs[key] and h(s)==x['prompt_sha256']
    def scoring(vals,arm):
        metrics=dict(exact=0,both_order=0,invalid=0,agreed_wrong=0,consistent=0);good={}
        for k in selected:
            gold=cases[k]['gold'];a,b=(vals[f'{k}|{arm}|{order}'] for order in ('original','reverse'))
            metrics['exact']+=(a==gold)+(b==gold);metrics['invalid']+=(a is None)+(b is None)
            ok=a==b==gold;good[k]=ok;metrics['both_order']+=ok;metrics['agreed_wrong']+=a==b and a is not None and a!=gold;metrics['consistent']+=a==b and a is not None
        return metrics,good
    baseline={arm:dict(census=sum(census[k][arm]==cases[k]['gold'] for k in cases),sample=sum(census[k][arm]==cases[k]['gold'] for k in selected),by_service={s:dict(total=sum(r['service']==s for r in cases.values()),correct=sum(r['service']==s and census[k][arm]==r['gold'] for k,r in cases.items())) for s in SERVICES}) for arm in ('target','history')}
    result=dict(selected=selected,eligible=len(cases),baseline=baseline,models={})
    for model in ('dory1','inkling3'):
        proc=json.loads((out/(model+'.receipt.json')).read_text());raw={};forced={};cost={x:dict(cpu_s=0,wall_s=0,tokens=0) for x in ('target','history')}
        if proc['exit']!=0:result['models'][model]=dict(incomplete=True,gate=False,process=proc);continue
        for l in (out/(model+'.tsv')).read_text().splitlines():
            if l.startswith('LOAD\t'):continue
            k,n,x,ch,c,w=l.split('\t');assert k in rows and k not in raw and ch in tuple('ABCD') and 0<int(n)<=512
            o=rows[k]['choices'];v=bytes.fromhex(x).decode(errors='replace').strip()
            raw[k]=o['ABCD'.index(v)] if v in tuple('ABCD') else None;forced[k]=o['ABCD'.index(ch)]
            p=cost[rows[k]['arm']];p['cpu_s']+=float(c);p['wall_s']+=float(w);p['tokens']+=int(n)
        assert set(raw)==set(forced)==set(rows)
        a,ac=scoring(forced,'target');b,bc=scoring(forced,'history')
        gains=sum(bc[k] and not ac[k] for k in ac);losses=sum(ac[k] and not bc[k] for k in ac)
        gates=dict(net_gain=gains-losses>=2,regressions=losses<=1,both_order=b['both_order']>=12,beats_lexical=b['both_order']>=baseline['history']['sample']+2)
        result['models'][model]=dict(target=dict(raw=scoring(raw,'target')[0],restricted=a,**cost['target']),history=dict(raw=scoring(raw,'history')[0],restricted=b,**cost['history']),gains=gains,losses=losses,gates=gates,gate=all(gates.values()),process=proc)
    k=next(iter(rows));x=rows[k]
    assert h(inputs[k]+' altered')!=x['prompt_sha256'] and x['choices'][::-1]!=x['choices'] and x['gold']!=next(v for v in x['choices'] if v!=x['gold'])
    assert set(list(rows)[1:])!=set(inputs) and '?' not in tuple('ABCD')
    result['controls']=5
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.output)
