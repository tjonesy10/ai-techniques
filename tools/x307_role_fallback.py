"""Run Dory only for cases held by deterministic source-role check."""
import argparse,hashlib,json,time
from pathlib import Path
from tools.x306_api_role_probe import prepare,ROOT
from tools.x305_api_argument_support import parse,variants,evaluate
from tools.x272_openbook_probe import run
FROZEN=ROOT/'benchmarks/api-bank-role-binding/manifest.json'

def selective(source,out):
    t=time.process_time();chosen,manifest=prepare(source,out/'all')
    assert (out/'all/manifest.json').read_bytes()==FROZEN.read_bytes()
    dev,_,_=parse(source);setup=time.process_time()-t
    anchors={};cpu=0.
    for key,case,_,_ in chosen:
        swap=next(a for mode,a,_ in variants(case,dev) if mode=='swap')
        start=time.process_time()
        g=evaluate(case,case['args'],'anchored_users');b=evaluate(case,swap,'anchored_users')
        cpu+=time.process_time()-start
        anchors[key]='gold' if g and not b else 'swap' if b and not g else None
    rows=[r for r in manifest if r['mode']=='schema' and anchors[r['source_key']] is None]
    keys={r['key'] for r in rows}
    raw=[l for l in (out/'all/inputs.tsv').read_text().splitlines() if l.split('\t')[0] in keys]
    assert len(raw)==len(rows)==38 and len(anchors)==24
    (out/'inputs.tsv').write_text('\n'.join(raw)+'\n')
    (out/'manifest.json').write_text(json.dumps({'rows':rows,'anchors':anchors},indent=2,sort_keys=True)+'\n')
    return rows,anchors,setup,cpu

def score(out,rows,anchors,setup,cpu):
    rr={l.split('\t')[0]:l.split('\t')[1:] for l in (out/'dory1.tsv').read_text().splitlines()[1:]}
    assert len(rr)==len(rows)==38
    groups={}
    receipts=[]
    for r in rows:
        n,raw,label,c,w=rr[r['key']]
        selected=r['choices'][ord(label)-65] if len(label)==1 and label in 'ABCD' else 'INVALID'
        v=dict(**r,selected=selected,tokens=int(n),cpu_s=float(c),wall_s=float(w));receipts.append(v);groups.setdefault(r['source_key'],[]).append(v)
    prior={r['key']:r for r in map(json.loads,(ROOT/'runs/X306-heldout-001/policy-rows.jsonl').read_text().splitlines())}
    decisions=[]
    for key,a in sorted(anchors.items()):
        if a is not None:
            actual=a
        else:
            g=groups[key];assert len(g)==2 and g[0]['choices']==g[1]['choices'][::-1]
            actual=g[0]['selected'] if g[0]['selected']==g[1]['selected'] and g[0]['selected'] in ('gold','swap') else None
        decisions.append(dict(key=key,anchor=a,actual=actual,prior_replay=prior[key]['fallback']))
    good=sum(r['actual']=='gold' for r in decisions);wrong=sum(r['actual']=='swap' for r in decisions)
    proc=json.loads((out/'dory1.receipt.json').read_text())
    total=proc['cpu_s']+cpu+setup
    gates=dict(exact_reproduction=all(r['actual']==r['prior_replay'] for r in decisions),zero_wrong=wrong==0,minimum_18=good>=18,
               actual_cpu_budget=bool(good) and total/good<=60,skip_ten=48-len(rows)==10,less_than_prior_schema_scoring=total<1024.7685)
    report=dict(correct=good,wrong=wrong,held=24-good-wrong,actual_forwards=len(rows),process=proc,setup_cpu_s=setup,anchor_cpu_s=cpu,
                actual_total_cpu_s=total,cpu_per_correct=total/good if good else None,tokens=sum(r['tokens'] for r in receipts),
                prior_schema_scoring_cpu_s=1024.7685,prior_replayed_fallback_scoring_cpu_s=852.360347589,gates=gates)
    for file,rs in [('rows.jsonl',receipts),('decisions.jsonl',decisions)]:
        (out/file).write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rs))
    (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--workspace',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    rows,anchors,setup,cpu=selective(a.source,a.output)
    assert run(a.workspace,a.output,'dory1')==0
    score(a.output,rows,anchors,setup,cpu)
