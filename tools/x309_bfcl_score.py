"""Separate reference-based scoring of frozen source-only proposals. No raw values archived."""
import argparse,collections,hashlib,json,math,time
from pathlib import Path
from tools.x309_bfcl_candidates import digest,load_questions
PIN={'simple':'2911a2bc00df82c4f999ffa64fedb0164cb88e96212ffa5972087eb91fd496ee','live_simple':'4a1988780cdd8a723967587614cb84a9f53aa5d6fd37f83c78a0dd7acc2f3d15'}
def norm(x):return ' '.join(x.casefold().split())
def match(v,a,typ):
    if typ=='string':return isinstance(v,str) and isinstance(a,str) and norm(v)==norm(a)
    if typ=='boolean':return type(v) is bool and type(a) is bool and v==a
    if typ=='integer':return type(v)is int and type(a)is int and v==a
    return type(v) in (int,float) and type(a) in (int,float) and math.isclose(v,a,rel_tol=1e-9,abs_tol=1e-9)
def matches(v,answers,typ):return any(match(v,a,typ) for a in answers)
def score(source,out):
    gen=json.loads((out/'generation.json').read_text());result={};artifact=[]
    for split,sha in PIN.items():
        t=time.process_time();path=source/'possible_answer'/f'BFCL_v3_{split}.json'
        assert hashlib.sha256(path.read_bytes()).hexdigest()==sha
        gt={r['id']:r['ground_truth'] for r in map(json.loads,path.read_text().splitlines())}
        cases={k:(q,f) for k,q,f in load_questions(source,split)[0]};cpu=time.process_time()-t
        receipts=[json.loads(l) for l in (out/f'{split}-private.jsonl').read_text().splitlines()]
        assert len(receipts)==2*len(cases)
        summaries={};excluded=set()
        for mode in ('global','field'):
            rs=[r for r in receipts if r['mode']==mode];assert len(rs)==len(cases)
            totals=collections.Counter();started=time.process_time()
            for r in rs:
                key=r['id'];q,f=cases[key];props=f['parameters']['properties'];tool=f['name']
                assert r['query_digest']==digest(q) and r['schema_digest']==digest(f) and r['tool']==tool
                g=gt[key]
                if not(len(g)==1 and set(g[0])=={tool} and set(g[0][tool])==set(props) and all(isinstance(v,list) and v for v in g[0][tool].values())):
                    excluded.add(key);continue
                answers=g[0][tool]
                # Independent exact-type candidate check; source answer lists are allowed alternatives per field.
                flags=[set(call)==set(props) and all(matches(call[k],answers[k],props[k]['type']) for k in props) for call in r['calls']]
                field_flags={k:any(matches(v,answers[k],props[k]['type']) for v in r['fields'][k]) for k in props}
                rank=next((i+1 for i,b in enumerate(flags) if b),None)
                totals['evaluated']+=1;totals['top1']+=rank==1;totals['top8']+=rank is not None
                totals['all_fields_top8']+=all(field_flags.values());totals['empty_candidates']+=not r['calls']
                totals['fields']+=len(props);totals['fields_covered']+=sum(field_flags.values())
                artifact.append(dict(split=split,id=key,mode=mode,schema_digest=r['schema_digest'],query_digest=r['query_digest'],candidate_digests=[digest(c) for c in r['calls']],accepted=flags,rank=rank,fields_covered=field_flags))
            elapsed=time.process_time()-started;cpu_s=gen[split]['proposal_cpu_s'][mode]
            summaries[mode]=dict(totals,proposal_cpu_s=cpu_s,scoring_cpu_s=elapsed,cpu_per_top8=cpu_s/totals['top8'] if totals['top8'] else None)
        g,f=summaries['global'],summaries['field'];n=f['evaluated'];assert n==g['evaluated'] and len(excluded)+n==len(cases)
        gates=dict(fifty_percent=f['top8']>=.50*n,ten_pp_gain=f['top8']>=g['top8']+.1*n,no_top1_loss=f['top1']>=g['top1'],cpu_budget=f['cpu_per_top8'] is not None and f['cpu_per_top8']<=.1)
        result[split]=dict(source_counts=gen[split]['counts'],reference_excluded=len(excluded),setup_cpu_s=gen[split]['setup_cpu_s']+cpu,summaries=summaries,gates=gates)
    result['function_name_overlap']=len({f['name'] for _,_,f in load_questions(source,'simple')[0]}&{f['name'] for _,_,f in load_questions(source,'live_simple')[0]})
    (out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in artifact));(out/'report.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');print(json.dumps(result,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();score(a.source,a.output)
