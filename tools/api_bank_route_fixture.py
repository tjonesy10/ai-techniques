"""Prepare a frozen source-derived API-Bank L1 paired route fixture; no tool execution."""
import argparse,hashlib,json,re,collections
from pathlib import Path
PIN='0d3155c5495399836b5b1f1cc4eb6d5d50efa16b2734af50a016a158e9dd79bb'
REV='12e8158b7628c168f07e8f31fbbe3445e99f44cf'
SALT='api-bank-route-source-v1:'
def h(x):return hashlib.sha256(x.encode()).hexdigest()
def compact(x):return ' '.join(x.split())
def source_cases(path):
    raw=path.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    data=json.loads(raw);assert len(data)==399
    eligible=[];counts=collections.Counter()
    for r in data:
        docs=[json.loads(l) for l in r['instruction'].split('API descriptions:',1)[1].strip().splitlines() if l.strip()]
        target=re.match(r'API-Request: \[([A-Za-z_][A-Za-z0-9_]*)\(',r['expected_output'].strip()).group(1)
        names=[a['name'] for a in docs]
        us=[l[6:] for l in r['input'].splitlines() if l.startswith('User: ')]
        counts['catalog_'+str(len(names))]+=1
        counts['target_present']+=target in names
        if len(names)!=4 or len(set(names))!=4 or target not in names or not us or len(r['input'].encode())>900 or not all(isinstance(a.get('description'),str) and 0<len(a['name'])<=70 for a in docs):
            continue
        key=h(r['file']+'|'+str(r['id']))
        eligible.append(dict(key=key,group=h(r['file']),name=target,names=names,docs=docs,full=compact(r['input']),current=compact(us[-1]),user_turns=len(us)))
    picked={}
    for r in sorted(eligible,key=lambda c:h(SALT+c['key'])):picked.setdefault(r['group'],r)
    assert len(eligible)==33 and len(picked)==12
    return list(picked.values()),dict(counts,eligible=len(eligible),unique_dialogues=len(picked))
def prepare(path,out):
    cases,counts=source_cases(path);rows=[];prompts=[]
    for c in cases:
        distract=sorted([n for n in c['names'] if n!=c['name']],key=lambda n:h(SALT+c['key']+n))
        label=c['name'];desc={x['name']:compact(x['description']) for x in c['docs']}
        present=[label,*distract[:2],None];absent=[*distract,None]
        for scope in ('full','current'):
            for arm,opts,expected in [('present',present,label),('absent',absent,None)]:
                ordered=sorted(opts,key=lambda x:h(SALT+c['key']+str(x)))
                for order,choices in [('forward',ordered),('reverse',ordered[::-1])]:
                    text='Select the API whose stated purpose matches the request. If no listed API matches, choose NONE. Request: '+c[scope]+' Options: '+' '.join(f'{l}) {x}: {desc[x]}' if x is not None else f'{l}) NONE' for l,x in zip('ABCD',choices))+' Answer:'
                    key=c['key']+'|'+scope+'|'+arm+'|'+order
                    rows.append(dict(key=key,group=c['group'],user_turns=c['user_turns'],scope=scope,arm=arm,order=order,choices=choices,expected=expected,prompt_sha256=h(text),prompt_bytes=len(text.encode())))
                    prompts.append(key+'\t'+text)
    out.mkdir(parents=True,exist_ok=True)
    (out/'manifest.json').write_text(json.dumps(dict(source_revision=REV,sha256=PIN,counts=counts,rows=rows),indent=2,sort_keys=True)+'\n')
    (out/'inputs.tsv').write_text('\n'.join(prompts)+'\n')
    print(counts,'prompts',len(rows),'max_bytes',max(x['prompt_bytes'] for x in rows),'selected single/multi',sum(x['user_turns']==1 for x in cases),sum(x['user_turns']>1 for x in cases))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();prepare(a.source,a.output)
