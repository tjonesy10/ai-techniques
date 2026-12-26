"""Strict separate-author answer check; no source answer enters generation."""
import argparse,collections,hashlib,json
from pathlib import Path
from tools.x311_bfcl_multiple_generate import load
from tools.x310_bfcl_model_score import unique,typed
from tools.x309_bfcl_score import matches
from tools.x309_bfcl_candidates import digest
SHA='244e00ce9395df948bcafc7bee64e8f9c87ef70887587d83cae45b13699f3047'
def proposed(raw,fs):
    try:
        d,_=json.JSONDecoder(object_pairs_hook=unique).raw_decode(raw.decode().lstrip())
        assert type(d)is dict and set(d)=={'tool','arguments'} and type(d['tool'])is str and type(d['arguments'])is dict
        meta=next(f['parameters']['properties'] for f in fs if f['name']==d['tool']);a=d['arguments']
        assert set(a)==set(meta) and all(typed(v,meta[k]['type']) for k,v in a.items())
        return d
    except (ValueError,UnicodeError,AssertionError,StopIteration,OverflowError):return None
def score(source,out):
    path=source/'possible_answer/BFCL_v3_multiple.json';assert hashlib.sha256(path.read_bytes()).hexdigest()==SHA
    refs={r['id']:r['ground_truth'] for r in map(json.loads,path.read_text().splitlines())}
    cases={key:(q,fs) for key,q,fs in load(source)[0]};manifest=json.loads((out/'manifest.json').read_text())['rows']
    baselines={r['uid']:r for r in map(json.loads,(out/'baseline-private.jsonl').read_text().splitlines())}
    proc=json.loads((out/'dory1.receipt.json').read_text());assert proc['exit']==0
    raw={r.split('\t')[0]:r.split('\t')[1:] for r in (out/'dory1-private.tsv').read_text().splitlines()[1:]}
    assert len(manifest)==len(raw)==len(baselines)==len(cases)==23
    receipt=[];tot=collections.Counter();cpu=0.;base_cpu=0.
    for r in manifest:
        uid=r['uid'];key=r['id'];q,fs=cases[key];tools={f['name']:f['parameters']['properties'] for f in fs}
        assert r['schema_digest']==digest(fs) and r['query_digest']==digest(q)
        g=refs[key]
        # A single reference call or multiple allowed single-function alternatives, never multi-call requests.
        # BFCL multiple question has one expected call. Retain reference-shape mismatches visibly.
        n,h,gen,stop,c,w=raw[uid];b=baselines[uid]['calls'];p=proposed(bytes.fromhex(h),fs)
        mixed=([p]+[x for x in b if digest(x)!=digest(p)])[:8] if p is not None else b
        assert [digest(x) for x in b]==r['baseline_digests']
        shared=dict(**r,raw_sha256=hashlib.sha256(bytes.fromhex(h)).hexdigest(),model_digest=digest(p) if p else None,model_valid=p is not None,mixed_digests=[digest(x) for x in mixed],input_tokens=int(n),generated_tokens=int(gen),stop=stop,cpu_s=float(c),wall_s=float(w))
        cpu+=float(c);base_cpu+=baselines[uid]['cpu_s']
        if not(len(g)==1 and len(g[0])==1):
            tot['reference_excluded']+=1;receipt.append(dict(**shared,reference_excluded=True));continue
        target,answers=next(iter(g[0].items()))
        if target not in tools or set(answers)!=set(tools[target]) or not all(isinstance(v,list) and v for v in answers.values()):
            tot['reference_excluded']+=1;receipt.append(dict(**shared,reference_excluded=True));continue
        def ok(call):
            a=call['arguments'];return call['tool']==target and set(a)==set(answers) and all(matches(a[k],answers[k],tools[target][k]['type']) for k in a)
        bf=[ok(x) for x in b];mf=[ok(x) for x in mixed];pc=p is not None and ok(p)
        tot.update(dict(n=1,valid=int(p is not None),model_tool=int(p is not None and p['tool']==target),model_exact=int(pc),base_tool=int(r['ranked_tools'][0]==target),base_top1=int(bool(bf) and bf[0]),base_top8=int(any(bf)),mixed_top1=int(bool(mf) and mf[0]),mixed_top8=int(any(mf)),new_correct=int(any(mf) and not any(bf)),lost_baseline=int(any(bf) and not any(mf))))
        receipt.append(dict(**shared,reference_excluded=False,model_tool_correct=p is not None and p['tool']==target,model_exact=pc,base_tool_correct=r['ranked_tools'][0]==target,baseline_flags=bf,mixed_flags=mf))
    n=tot['n'];assert n+tot['reference_excluded']==23
    gates=dict(half=tot['mixed_top8']>=.5*n,five_new=tot['new_correct']>=5,no_loss=tot['lost_baseline']==0,no_top1_loss=tot['mixed_top1']>=tot['base_top1'],cpu_budget=tot['mixed_top8']>0 and (cpu+base_cpu)/tot['mixed_top8']<=80,coverage=n>=20)
    report=dict(totals=dict(tot),gates=gates,model_cpu_s=cpu,baseline_cpu_s=base_cpu,process=proc,combined_cpu_per_correct=(cpu+base_cpu)/tot['mixed_top8'] if tot['mixed_top8'] else None)
    (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');(out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in receipt));print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();score(a.source,a.output)
