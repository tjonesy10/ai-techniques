"""Pinned competence-only Dory sense readout; no raw text in published evidence."""
import collections
import hashlib
import json
import math
import os
from pathlib import Path
import re
import resource
import subprocess
import sys
import time
from tools.x572_grainwic import parse, project, sha

SOURCE='98b168b0a1d5677d5c9a8c7e61bc04f0fdea2f4a18733a65a3671ae993c39da7'
WEIGHT='ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c'
REV='c7a2009584dce855eb7dece379010e89f1ceb521'
ROOT=Path(__file__).resolve().parents[1]

def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def selected(source):
    if digest(source)!=SOURCE:raise ValueError('source digest')
    prior=json.loads((ROOT/'runs/X572-dev-001/forward.json').read_text())
    qual=prior['qualification']
    assert len(qual)==len({r['group_sha256'] for r in qual})==32
    assert not {r['group_sha256'] for r in qual}&{r['group_sha256'] for r in prior['assessment']}
    lines=source.read_text().splitlines()
    for item in qual:
        i=item['row']; row=parse(lines[i])
        assert sha(project('fine_grained',i,row)['key'])==item['pair_sha256']
        yield item,row

def prompt(row,view):
    w,a,b=(' '.join(row[k].split()) for k in ('word','sentence1','sentence2'))
    options='A: Same meaning. B: Different meaning.'
    if view:a,b=b,a;options='A: Different meaning. B: Same meaning.'
    return f'Does the word [{w}] express exactly the same meaning in both sentences? Distinguish fine-grained senses, not just broad topic. Sentence 1: {a} Sentence 2: {b} {options} Answer:'

def prepare(source,out):
    out.mkdir(exist_ok=True,parents=True)
    for view in (0,1):
        (out/f'input-{view}.tsv').write_text(''.join(f"{i['row']}-{view}\t2\t{prompt(r,view)}\n" for i,r in selected(source)))

def execute(out,workspace,probe):
    weight=workspace/'dory/dory-q4.gguf'
    runtime=workspace/'dory/llama.cpp'
    assert digest(weight)==WEIGHT
    assert subprocess.check_output(['git','-C',str(runtime),'rev-parse','HEAD'],text=True).strip()==REV
    for depth in (1,2):
        for view in (0,1):
            dest=out/f'raw-{depth}-{view}.tsv'
            before=resource.getrusage(resource.RUSAGE_CHILDREN); t=time.monotonic()
            with (out/f'input-{view}.tsv').open('rb') as src,dest.open('wb') as stdout,(out/f'log-{depth}-{view}.txt').open('wb') as stderr:
                try:
                    rc=subprocess.run([str(probe),str(weight),str(depth)],stdin=src,stdout=stdout,stderr=stderr,timeout=600,env={'PATH':'/usr/bin:/bin:/usr/local/bin','HOME':'/tmp','TMPDIR':'/tmp','LANG':'C.UTF-8'}).returncode
                except subprocess.TimeoutExpired:rc=124
            end=resource.getrusage(resource.RUSAGE_CHILDREN)
            info={'depth':depth,'view':view,'exit_code':rc,'cpu_s':end.ru_utime+end.ru_stime-before.ru_utime-before.ru_stime,'wall_s':time.monotonic()-t,'peak_child_rss_kib':end.ru_maxrss,'raw_sha256':digest(dest),'weight_sha256':WEIGHT,'runtime_rev':REV,'probe_sha256':digest(probe),'input_sha256':digest(out/f'input-{view}.tsv')}
            (out/f'process-{depth}-{view}.json').write_text(json.dumps(info,indent=2)+'\n')
            print(info,flush=True)

def read_raw(path,expected):
    result={};load=None
    for line in path.read_text().splitlines():
        f=line.split('\t')
        if f[0]=='LOAD':
            if load is not None or len(f)!=3:raise ValueError('duplicate load')
            load=list(map(float,f[1:]));continue
        if len(f)!=9 or f[0] not in expected or f[0] in result:raise ValueError('bad prediction ID')
        i,n,raw,choice,cpu,wall,a,b,z=f
        a,b,z,cpu,wall=map(float,(a,b,z,cpu,wall))
        if not all(map(math.isfinite,(a,b,z,cpu,wall))) or choice!=('A' if a>=b else 'B') or not 0<int(n)<=1024 or min(cpu,wall)<0:raise ValueError('invalid score')
        bytes.fromhex(raw)
        result[i]={'choice':choice,'raw_token_hex':raw,'tokens':int(n),'cpu_s':cpu,'wall_s':wall,'a':a,'b':b,'log_normalizer':z}
    if set(result)!=set(expected) or load is None:raise ValueError('incomplete')
    return result,load

def lexical(row):
    w=row['word'].casefold()
    a,b=({x for x in re.findall(r'\w+',row[k].casefold()) if x!=w} for k in ('sentence1','sentence2'))
    return len(a&b)/max(1,len(a|b))>=0.15

def score(source,out,dest):
    rows=list(selected(source))
    baselines=collections.Counter()
    gold={}
    for i,r in rows:
        label=r['label']
        if label not in ('True','False'):raise ValueError('publisher label schema')
        same=label=='True'
        gold[i['row']]=same
        baselines['always_same']+=same
        baselines['always_different']+=not same
        baselines['lexical']+=lexical(r)==same
    metrics={}; receipts=[]
    for depth in (1,2):
        by_view=[];processes=[] 
        for view in (0,1):
            raw=out/f'raw-{depth}-{view}.tsv'
            info=json.loads((out/f'process-{depth}-{view}.json').read_text())
            if info['exit_code'] or info['raw_sha256']!=digest(raw) or info['input_sha256']!=digest(out/f'input-{view}.tsv'):raise ValueError('process failure or mismatch')
            preds,load=read_raw(raw,{f'{i}-{view}' for i in gold})
            processes.append(dict(info,load=load))
            by_view.append({i:preds[f'{i}-{view}']['choice']==('B' if view else 'A') for i in gold})
            for item,r in rows:
                i=item['row']
                q=preds[f'{i}-{view}']
                receipts.append(dict(row=i,depth=depth,view=view,pair_sha256=item['pair_sha256'],group_sha256=item['group_sha256'],gold_same=gold[i],predicted_same=by_view[-1][i],**q))
        both=sum(by_view[0][i]==by_view[1][i]==gold[i] for i in gold)
        cpu=sum(x['cpu_s'] for x in processes)
        metrics[str(depth)]={'both_correct':both,'per_view_correct':[sum(v[i]==gold[i] for i in gold) for v in by_view],
            'stable_wrong':sum(by_view[0][i]==by_view[1][i]!=gold[i] for i in gold),
            'unstable':sum(by_view[0][i]!=by_view[1][i] for i in gold),'cpu_s':cpu,'cpu_per_both_correct':cpu/both if both else None,
            'wall_s':sum(x['wall_s'] for x in processes),'peak_child_rss_kib':max(x['peak_child_rss_kib'] for x in processes),
            'competent':both>=24 and both>=max(baselines.values())+4,'processes':processes}
    dest.write_text(json.dumps({'baseline_both':dict(baselines),'gold_same_count':sum(gold.values()),'metrics':metrics,'receipts':receipts},indent=2)+'\n')

if __name__=='__main__':
    op=sys.argv[1]
    if op=='prepare':prepare(Path(sys.argv[2]),Path(sys.argv[3]))
    elif op=='execute':execute(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]))
    elif op=='score':score(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]))
