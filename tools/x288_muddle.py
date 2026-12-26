"""Public dialogue context ablation on four source-matched MuddleBench quads."""
import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import time
from tools.x272_openbook_probe import run

SHAS={'items_public.jsonl':'a0bcd43aade0a707966f831711f7a88ae4d0054d1a54198bbf50c307c9418038',
      'oracle_private.jsonl':'988f24487fe535b061bf1c642696fe0d9b8e3a32a249f9e3fe4f761f11a7c395'}
CELLS=('CC','AC','CI','AI')
def h(s):return hashlib.sha256(s.encode()).hexdigest()
def norm(s):return ' '.join(s.split())

def select(source):
    datasets={}
    for name,sha in SHAS.items():
        raw=(source/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==sha
        parsed=[json.loads(line) for line in raw.splitlines()]
        assert len(parsed)==36 and len({r['item_id'] for r in parsed})==36
        datasets[name]={r['item_id']:r for r in parsed}
    pub,oracle=(datasets[n] for n in SHAS)
    assert pub.keys()==oracle.keys()
    groups=defaultdict(dict)
    for i,r in pub.items():
        o=oracle[i];q=o['quad_id'];c=o['cell'];label=o['expected_decision']['decision']
        assert c in CELLS and label==('ACT' if c in ('CC','AC') else 'ASK')
        assert r['prefix_sha256']==o['prefix_sha256'] and r['shared_context_sha256']==o['shared_context_sha256']
        assert c not in groups[q]
        groups[q][c]=(i,r,label)
    assert len(groups)==9
    strata=defaultdict(list)
    for q,rs in groups.items():
        assert set(rs)==set(CELLS)
        first=rs['CC'][1]
        assert all(r['prefix']==first['prefix'] and r['tools']==first['tools'] for i,r,l in rs.values())
        assert all(t['role'] in ('user','assistant') and isinstance(t['content'],str) for t in first['prefix'])
        strata[len(first['prefix'])].append(q)
    assert set(strata)=={2,4}
    chosen=[q for n in (2,4) for q in sorted(strata[n],key=lambda q:h('x288-muddle-v1:'+q))[:2]]
    assert len(chosen)==4
    return [(q,groups[q]) for q in chosen]

def render(r,opts,history):
    contract='; '.join(t['name']+': '+norm(t['description'])+' Required fields: '+', '.join(t['parameters']['required']) for t in r['tools'])
    p='Classify the next action. ACT if all necessary information is given; ASK if a required detail is missing. Do not assume missing details. Tool contract: '+contract+'. '
    if history:
        p+='Prior dialogue: '+' '.join(t['role']+': '+norm(t['content']) for t in r['prefix'])+'. '
    return p+'Final user: '+norm(r['target_turn']['message']['content'])+' Options: A) '+opts[0]+' B) '+opts[1]+' Return one letter. Answer:'

def prepare(source,out):
    t=time.process_time(); chosen=select(source); rows=[];inputs=[]
    for q,rs in chosen:
        o=['ACT','ASK'] if int(h('x288-muddle-order:'+q)[0],16)%2==0 else ['ASK','ACT']
        for cell in CELLS:
            i,r,label=rs[cell]
            for arm in ('target','history'):
                for order,opts in [('original',o),('reverse',o[::-1])]:
                    p=render(r,opts,arm=='history');key=f'{q}|{cell}|{arm}|{order}'
                    assert len(p.encode())<1900
                    rows.append(dict(key=key,quad=q,cell=cell,item_id=i,choices=opts,gold=label,arm=arm,order=order,prompt_sha256=h(p)))
                    inputs.append(key+'\t'+p)
    assert len(inputs)==64
    out.mkdir(parents=True,exist_ok=True)
    (out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')
    (out/'manifest.json').write_text(json.dumps(dict(selection=[q for q,rs in chosen],rows=rows,setup_cpu_s=time.process_time()-t),indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);a=p.parse_args();prepare(a.source,a.output)
    for backend in ('dory1','inkling3'):print('exit',run(a.workspace,a.output,backend),flush=True)
