"""Source-span-to-slot routing on original SGD test shards."""
import argparse,hashlib,json,re,random,time
from collections import defaultdict
from pathlib import Path
from tools.x272_openbook_probe import run

FILES={'schema.json':'0b4af32e01695aec4788681fe6b22fb7ee908907269f5ac7167d01f4c4132bcb',
'dialogues_001.json':'1fa13b0fe607100bc66ed15e0490df9c52a2cec087ca9733e0f506755eef0ada',
'dialogues_002.json':'b3b2a2596fad9146e96e4e1aa288f975332e2c7a3153bb2379d75e8d71c35a20',
'dialogues_003.json':'b595a04f7848aed76d11e82250089023e42a6e5ce047c78b8ddd0f4856dcbecb'}
SERVICES=('Flights_4','RentalCars_3','Restaurants_2','Hotels_4')
STOP=set('a an the of in on for to at with is are you your i me my it and or this that do does can could would like want please what which how be have has'.split())
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def norm(s):return ' '.join(s.split())
def words(s):return set(re.findall(r'[a-z0-9]+',re.sub(r'([a-z])([A-Z])',r'\1 \2',s).casefold()))-STOP

def load(source):
    data={}
    for name,sha in FILES.items():
        b=(source/name).read_bytes();assert hashlib.sha256(b).hexdigest()==sha;data[name]=json.loads(b)
    schemas={s['service_name']:s for s in data.pop('schema.json')};eligible=[];ids=set()
    for name,ds in data.items():
        for d in ds:
            did=d['dialogue_id'];assert did not in ids;ids.add(did);prev={}
            for i,t in enumerate(d['turns']):
                if t['speaker']!='USER':continue
                for f in t['frames']:
                    service=f['service'];state=f['state'];now=state['slot_values'];old=prev.get(service,{});prev[service]=now
                    change=[k for k,v in now.items() if old.get(k)!=v]
                    if service not in SERVICES or i==0 or len(t['frames'])!=1 or len(change)!=1 or set(old)-set(now) or len(f['slots'])!=1:continue
                    gold=change[0];sp=f['slots'][0];v=t['utterance'][sp['start']:sp['exclusive_end']]
                    if sp['slot']!=gold or v.casefold() not in [z.casefold() for z in now[gold]]:continue
                    schema=schemas[service];intent=next((x for x in schema['intents'] if x['name']==state['active_intent']),None)
                    if not intent:continue
                    fields=set(intent['required_slots'])|set(intent['optional_slots']);slots={x['name']:x for x in schema['slots']}
                    if gold not in fields:continue
                    same=[k for k in fields if slots[k]['is_categorical']==slots[gold]['is_categorical']]
                    if len(same)<4:continue
                    key=did+'|'+str(i);others=sorted((x for x in same if x!=gold),key=lambda x:h('x291-slot-option:'+key+'|'+x))[:3];choices=[gold]+others
                    random.Random(int(h('x291-slot-order:'+key)[:16],16)).shuffle(choices)
                    assert d['turns'][i-1]['speaker']=='SYSTEM'
                    eligible.append(dict(key=key,dialogue=did,service=service,intent=intent['name'],gold=gold,source_file=name,span_start=sp['start'],span_end=sp['exclusive_end'],span=v,target=t['utterance'],history=d['turns'][i-1]['utterance'],choices=choices,descriptions={x:slots[x]['description'] for x in choices}))
    assert len(eligible)==169
    return sorted(eligible,key=lambda r:r['key'])

def lexical(r,history):
    w=words(r['target']+(' '+r['history'] if history else ''))
    return min(r['choices'],key=lambda k:(-len(w&words(k+' '+r['descriptions'][k])),k))

def render(r,o,history):
    s='Route the given exact user text span to one memory field. Service: '+r['service']+'. Intent: '+r['intent']+'. '
    if history:s+='Previous assistant: '+norm(r['history'])+'. '
    return s+'Current user: '+norm(r['target'])+'. Source span: '+norm(r['span'])+'. Options: '+' '.join(f'{l}) {k}: {norm(r["descriptions"][k])}' for l,k in zip('ABCD',o))+' Return one letter. Answer:'

def prepare(source,out):
    t=time.process_time();eligible=load(source);selected=[]
    for service in SERVICES:
        seen=set()
        for r in sorted((r for r in eligible if r['service']==service),key=lambda r:h('x291-slot-case:'+r['key'])):
            if r['dialogue'] in seen:continue
            selected.append(r);seen.add(r['dialogue'])
            if len(seen)==4:break
        assert len(seen)==4
    manifest=[];inputs=[];census=[]
    for r in eligible:
        census.append(dict(key=r['key'],gold=r['gold'],service=r['service'],target=lexical(r,False),history=lexical(r,True)))
    for r in selected:
        o=r['choices']
        for arm in ('target','history'):
            for order,opts in [('original',o),('reverse',o[::-1])]:
                key=r['key']+'|'+arm+'|'+order;p=render(r,opts,arm=='history');assert len(p.encode())<1900
                manifest.append(dict(key=key,case=r['key'],gold=r['gold'],service=r['service'],choices=opts,arm=arm,order=order,prompt_sha256=h(p),source_file=r['source_file'],span_start=r['span_start'],span_end=r['span_end'],span_sha256=h(r['span'])))
                inputs.append(key+'\t'+p)
    assert len(inputs)==64
    out.mkdir(parents=True,exist_ok=True)
    (out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')
    (out/'manifest.json').write_text(json.dumps(dict(selection=[r['key'] for r in selected],rows=manifest,census=census,setup_cpu_s=time.process_time()-t),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);a=p.parse_args();prepare(a.source,a.output)
    for backend in ('dory1','inkling3'):print('exit',run(a.workspace,a.output,backend),flush=True)
