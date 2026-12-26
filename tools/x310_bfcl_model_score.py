"""Separate source answer audit; no candidate-generation feedback."""
import argparse,hashlib,json,math,collections
from pathlib import Path
from tools.x309_bfcl_candidates import load_questions,digest
from tools.x309_bfcl_score import PIN,matches
def unique(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError('duplicate key')
        d[k]=v
    return d
def typed(v,typ):
    return ((typ=='string' and type(v)is str) or (typ=='boolean' and type(v)is bool) or (typ=='integer' and type(v)is int) or (typ in ('number','float') and type(v) in (int,float) and math.isfinite(v)))
def proposal(raw,props):
    try:
        text=raw.decode('utf-8').lstrip()
        # Require object at first nonwhitespace byte, allow suffix from final token.
        d,end=json.JSONDecoder(object_pairs_hook=unique).raw_decode(text)
        if not isinstance(d,dict) or set(d)!=set(props) or not all(typed(v,props[k]['type']) for k,v in d.items()):return None
        return d
    except (ValueError,UnicodeError,OverflowError):return None
def score(source,out,backend):
    manifest=json.loads((out/'manifest.json').read_text());baseline={r['uid']:r for r in map(json.loads,(out/'baseline-private.jsonl').read_text().splitlines())}
    proc=json.loads((out/(backend+'.receipt.json')).read_text());assert proc['exit']==0
    lines=(out/(backend+'-private.tsv')).read_text().splitlines();assert lines[0].startswith('LOAD\t');rr={}
    for line in lines[1:]:
        uid,n,raw,gen,stop,c,w=line.split('\t');assert uid not in rr
        rr[uid]=(int(n),bytes.fromhex(raw),int(gen),stop,float(c),float(w))
    assert len(manifest)==len(rr)==len(baseline)==24
    rows=[];report={}
    for split,sha in PIN.items():
        path=source/'possible_answer'/f'BFCL_v3_{split}.json';assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
        gt={r['id']:r['ground_truth'] for r in map(json.loads,path.read_text().splitlines())}
        cases={k:(q,f) for k,q,f in load_questions(source,split)[0]}
        totals=collections.Counter();cpu=0.;base_cpu=0.
        for r in [x for x in manifest if x['split']==split]:
            uid=r['uid'];key=r['id'];q,f=cases[key];props=f['parameters']['properties'];tool=f['name']
            assert r['query_digest']==digest(q) and r['schema_digest']==digest(f)
            g=gt[key];assert len(g)==1 and set(g[0])=={tool} and set(g[0][tool])==set(props)
            values=g[0][tool];assert all(isinstance(v,list) and v for v in values.values())
            n,raw,gen,stop,c,w=rr[uid];assert 0<=gen<=96 and n>0
            b=baseline[uid]['baseline'];assert [digest(x) for x in b]==r['baseline_digests'];base_cpu+=baseline[uid]['baseline_cpu_s'];cpu+=c
            p=proposal(raw,props);mixed=([p]+[x for x in b if digest(x)!=digest(p)])[:8] if p is not None else b
            def flags(calls):return [set(c)==set(props) and all(matches(c[k],values[k],props[k]['type']) for k in props) for c in calls]
            bf,mf,pf=flags(b),flags(mixed),flags([p]) if p is not None else []
            totals.update({'n':1,'valid':int(p is not None),'model_correct':int(any(pf)),'base_top1':int(bool(bf) and bf[0]),'base_top8':int(any(bf)),'mixed_top1':int(bool(mf) and mf[0]),'mixed_top8':int(any(mf)),'lost_baseline':int(any(bf) and not any(mf)),'new_correct':int(any(mf) and not any(bf))})
            rows.append(dict(**r,raw_sha256=hashlib.sha256(raw).hexdigest(),model_digest=digest(p) if p is not None else None,valid=p is not None,model_correct=any(pf),baseline_flags=bf,mixed_digests=[digest(x) for x in mixed],mixed_flags=mf,input_tokens=n,generated_tokens=gen,stop=stop,cpu_s=c,wall_s=w))
        n=totals['n'];assert n==12
        quality=dict(fifty_percent=totals['mixed_top8']>=6,two_more=totals['new_correct']>=2,no_loss=totals['lost_baseline']==0,no_top1_loss=totals['mixed_top1']>=totals['base_top1'],cpu_budget=totals['mixed_top8']>0 and (cpu+base_cpu)/totals['mixed_top8']<=60)
        report[split]=dict(totals=dict(totals),model_cpu_s=cpu,baseline_cpu_s=base_cpu,mixed_cpu_per_correct=(cpu+base_cpu)/totals['mixed_top8'] if totals['mixed_top8'] else None,gates=quality)
    report['process']=proc
    (out/(backend+'-rows.jsonl')).write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows));(out/(backend+'-report.json')).write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--backend',choices=('dory1','inkling3'),default='dory1');a=p.parse_args();score(a.source,a.output,a.backend)
