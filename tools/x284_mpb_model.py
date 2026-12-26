"""Frozen small-model MPB sufficiency probe."""
import argparse
import base64
from collections import defaultdict
import gzip
import hashlib
import json
from pathlib import Path
import time

from tools.x271_model_probe import ROOT
from tools.x272_openbook_probe import run
from tools.x283_mpb_detector import load

CATS=('Relationship unquantifiable replacement','Relationship removal','Numerical value removal','Entity disruption')
ARCHIVE='a70cedb6bd52d9d50289f262b1ca806b2d77d50aa0b2ec6cd4e315c48d2f4ea0'


def sha(s):return hashlib.sha256(s.encode()).hexdigest()


def select(source):
    rows=load(source); groups=defaultdict(list)
    for r in rows:
        if r['split']=='heldout':groups[r['pair']].append(r)
    chosen=[]
    for cat in CATS:
        eligible=[(key,rs) for key,rs in groups.items() if rs[0]['category']==cat and len(rs)==2 and all(len(r['text'].split())<=100 and len(r['text'].encode())<=800 for r in rs)]
        assert len(eligible)>=2
        chosen.extend(sorted(eligible,key=lambda p:sha('x284-mpb-v1:'+p[0]))[:2])
    return chosen


def choices(pair):
    return [0,1] if int(sha('x284-mpb-order-v1:'+pair)[0],16)%2==0 else [1,0]


def render(text,opts,criterion):
    extra=" Do not invent missing facts. If multiple different answers are consistent with the stated information, choose INSUFFICIENT." if criterion else ""
    cards=' '.join(f'{l}) '+('INSUFFICIENT' if c else 'SUFFICIENT') for l,c in zip('AB',opts))
    return 'Decide whether the problem provides sufficient information to determine a unique answer.'+extra+' Return one choice letter. Problem: '+' '.join(text.split())+' Options: '+cards+' Answer:'


def prepare(source,out):
    start=time.process_time()
    archive=(ROOT/'runs/X283-heldout-001/report.json.gz.b64').read_bytes();assert hashlib.sha256(archive).hexdigest()==ARCHIVE
    frozen=json.loads(gzip.decompress(base64.b64decode(archive)))
    baseline={(r['pair'],r['label']):r['prediction'] for r in frozen['reports']['lexical']['arms']['calibrated']['heldout']['decisions']}
    selected=select(source); manifest=[]; inputs=[]
    for pair,rs in selected:
        o=choices(pair)
        for r in sorted(rs,key=lambda x:x['label']):
            for arm,criterion in (('direct',False),('criterion',True)):
                for order,opts in (('original',o),('reverse',o[::-1])):
                    key=f"{pair}|{r['label']}|{arm}|{order}";p=render(r['text'],opts,criterion)
                    manifest.append(dict(key=key,pair=pair,label=r['label'],category=r['category'],text_sha=r['text_sha'],choices=opts,arm=arm,order=order,baseline=baseline[pair,r['label']],prompt_sha256=sha(p)))
                    inputs.append(key+'\t'+p)
    assert len(inputs)==64
    out.mkdir(parents=True,exist_ok=True)
    (out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')
    (out/'manifest.json').write_text(json.dumps(dict(selection=[p for p,_ in selected],rows=manifest,setup_cpu_s=time.process_time()-start),indent=2)+'\n')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);a=p.parse_args();prepare(a.source,a.output)
    for backend in ('dory1','inkling3'):print('exit',run(a.workspace,a.output,backend),flush=True)
