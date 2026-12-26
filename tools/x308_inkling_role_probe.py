"""Matched schema-only Inkling and fixed model cascades, no actual API calls."""
import argparse,json,time
from pathlib import Path
from tools.x306_api_role_probe import prepare,ROOT
from tools.x305_api_argument_support import parse,variants,evaluate
from tools.x272_openbook_probe import run
FROZEN=ROOT/'benchmarks/api-bank-role-binding/manifest.json'
MODES=('anchor','inkling','fallback','dory_fallback','dory_then_inkling','inkling_then_dory','consensus')
def prep(source,out):
    t=time.process_time();chosen,manifest=prepare(source,out/'all')
    assert (out/'all/manifest.json').read_bytes()==FROZEN.read_bytes()
    dev,_,_=parse(source);setup=time.process_time()-t;anchors={};cpu=0.
    for key,case,_,_ in chosen:
        swap=next(a for mode,a,_ in variants(case,dev) if mode=='swap')
        start=time.process_time()
        g=evaluate(case,case['args'],'anchored_users');b=evaluate(case,swap,'anchored_users')
        cpu+=time.process_time()-start
        anchors[key]='gold' if g and not b else 'swap' if b and not g else None
    rows=[r for r in manifest if r['mode']=='schema']
    keys={r['key'] for r in rows};raw=[l for l in (out/'all/inputs.tsv').read_text().splitlines() if l.split('\t')[0] in keys]
    assert len(raw)==len(rows)==48 and len(anchors)==24
    (out/'inputs.tsv').write_text('\n'.join(raw)+'\n')
    (out/'manifest.json').write_text(json.dumps({'rows':rows,'anchors':anchors},indent=2,sort_keys=True)+'\n')
    return rows,anchors,setup,cpu

def decisions(anchor,dory,inkling):
    def first(*xs):return next((v for v in xs if v is not None),None)
    return dict(anchor=anchor,inkling=inkling,fallback=first(anchor,inkling),dory_fallback=first(anchor,dory),
                dory_then_inkling=first(anchor,dory,inkling),inkling_then_dory=first(anchor,inkling,dory),
                consensus=first(anchor,dory if dory==inkling else None))

def score(out,rows,anchors,setup,cpu):
    rr={l.split('\t')[0]:l.split('\t')[1:] for l in (out/'inkling3.tsv').read_text().splitlines()[1:]};assert len(rr)==len(rows)==48
    groups={};receipts=[]
    for r in rows:
        n,raw,label,c,w=rr[r['key']]
        selected=r['choices'][ord(label)-65] if len(label)==1 and label in 'ABCD' else 'INVALID'
        v=dict(**r,selected=selected,tokens=int(n),cpu_s=float(c),wall_s=float(w));receipts.append(v);groups.setdefault(r['source_key'],[]).append(v)
    prior={r['key']:r for r in map(json.loads,(ROOT/'runs/X306-heldout-001/policy-rows.jsonl').read_text().splitlines())}
    policies=[]
    for key,a in sorted(anchors.items()):
        g=groups[key];assert len(g)==2 and g[0]['choices']==g[1]['choices'][::-1]
        i=g[0]['selected'] if g[0]['selected']==g[1]['selected'] and g[0]['selected'] in ('gold','swap') else None
        d=prior[key]['schema'];assert a==prior[key]['anchor']
        ic=sum(r['cpu_s'] for r in g);dc=prior[key]['schema_cpu_s'];it=sum(r['tokens'] for r in g);dt=prior[key]['schema_tokens']
        p=dict(key=key,inkling_model=i,dory_model=d,**decisions(a,d,i))
        p['costs']=dict(anchor=0,inkling=ic,fallback=ic if a is None else 0,dory_fallback=dc if a is None else 0,
             dory_then_inkling=(dc+(ic if d is None else 0)) if a is None else 0,
             inkling_then_dory=(ic+(dc if i is None else 0)) if a is None else 0,
             consensus=ic+dc if a is None else 0)
        p['tokens_by_mode']=dict(anchor=0,inkling=it,fallback=it if a is None else 0,dory_fallback=dt if a is None else 0,
             dory_then_inkling=(dt+(it if d is None else 0)) if a is None else 0,
             inkling_then_dory=(it+(dt if i is None else 0)) if a is None else 0,
             consensus=it+dt if a is None else 0)
        policies.append(p)
    summary={}
    for m in MODES:
        good=sum(r[m]=='gold' for r in policies);wrong=sum(r[m]=='swap' for r in policies)
        cost=sum(r['costs'][m] for r in policies)+(cpu if m!='inkling' else 0)
        summary[m]=dict(correct=good,wrong=wrong,held=24-good-wrong,cpu_s=cost,cpu_per_correct=cost/good if good else None,
                        tokens=sum(r['tokens_by_mode'][m] for r in policies))
    a=summary['anchor'];i=summary['inkling'];f=summary['fallback'];d=summary['dory_fallback']
    gates=dict(fallback=dict(preserve_anchor=f['correct']>=a['correct'],no_added_wrong=f['wrong']<=a['wrong'],eighteen_correct=f['correct']>=18,no_wrong=f['wrong']==0,cpu_budget=f['cpu_per_correct'] is not None and f['cpu_per_correct']<=60),
               dory_then_inkling={},inkling_then_dory={},consensus={})
    for m,b in [('dory_then_inkling',d),('inkling_then_dory',f)]:
        s=summary[m];gates[m]=dict(two_more=s['correct']>=b['correct']+2,no_added_wrong=s['wrong']<=b['wrong'],
             nonincrease_cpu_per_correct=s['cpu_per_correct'] is not None and b['cpu_per_correct'] is not None and s['cpu_per_correct']<=b['cpu_per_correct'])
    c=summary['consensus'];gates['consensus']=dict(preserve_best_correct=c['correct']>=max(d['correct'],f['correct']),lower_wrong=c['wrong']<min(d['wrong'],f['wrong']),
             nonincrease_cpu_per_correct=c['cpu_per_correct'] is not None and d['cpu_per_correct'] is not None and f['cpu_per_correct'] is not None and c['cpu_per_correct']<=min(d['cpu_per_correct'],f['cpu_per_correct']))
    proc=json.loads((out/'inkling3.receipt.json').read_text());report=dict(policies=summary,gates=gates,process=proc,setup_cpu_s=setup,anchor_cpu_s=cpu)
    for name,rs in [('rows.jsonl',receipts),('policy-rows.jsonl',policies)]:
        (out/name).write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rs))
    (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',required=True,type=Path);p.add_argument('--workspace',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    rows,anchors,setup,cpu=prep(a.source,a.output)
    assert run(a.workspace,a.output,'inkling3')==0
    score(a.output,rows,anchors,setup,cpu)
