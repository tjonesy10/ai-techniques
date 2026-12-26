"""Independent object scan plus separate first-assistant reference/result checks."""
import argparse,json,hashlib,collections
from pathlib import Path
from tools.x312_glaive_generate import rows,project
from tools.x311_bfcl_multiple_generate import baseline
from tools.x311_bfcl_multiple_audit import proposal
from tools.x312_glaive_score import first_reference,explicit_hold
from tools.x310_bfcl_model_audit import compatible
from tools.x309_bfcl_candidates import digest
def audit(source,out):
    rawsource=rows(source);cases,counts=project(source);manifest=json.loads((out/'manifest.json').read_text());assert manifest['counts']==counts
    results=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()));raw={l.split('\t')[0]:l.split('\t')[1:] for l in (out/'dory1-private.tsv').read_text().splitlines()[1:]};prompts=dict(l.split('\t') for l in (out/'inputs.tsv').read_text().splitlines())
    assert len(cases)==len(results)==len(raw)==len(prompts)==24
    tot=collections.Counter();checks=0
    for (i,q,fs),r,frozen in zip(cases,results,manifest['rows']):
        uid=digest(i);assert r['uid']==uid and all(r[k]==v for k,v in frozen.items())
        assert r['query_digest']==digest(q) and r['schema_digest']==digest(fs) and r['prompt_sha256']==hashlib.sha256(bytes.fromhex(prompts[uid])).hexdigest()
        ranked,b=baseline(q,fs);assert ranked==r['ranked_tools'] and [digest(x) for x in b]==r['baseline_digests']
        n,h,gen,stop,c,w=raw[uid];data=bytes.fromhex(h);assert hashlib.sha256(data).hexdigest()==r['raw_sha256']
        assert (r['input_tokens'],r['generated_tokens'],r['stop'],r['cpu_s'],r['wall_s'])==(int(n),int(gen),stop,float(c),float(w))
        tools={f['name']:f['parameters']['properties'] for f in fs};p=proposal(data,tools);hold=explicit_hold(data)
        assert r['valid_model']==(p is not None) and r['model_digest']==(digest(p) if p else None) and r['explicit_hold']==hold
        mix=b if p is None else ([p]+[x for x in b if digest(x)!=digest(p)])[:8];assert r['mixed_digests']==[digest(x) for x in mix]
        kind,ref=first_reference(rawsource[i]['chat'],fs);assert r['reference_kind']==kind and r['reference_digest']==(digest(ref) if ref else None);tot[kind]+=1
        if kind=='call':
            target=ref['tool'];a=ref['arguments'];props=tools[target]
            def ok(x):
                nonlocal checks
                checks+=1
                return x is not None and x['tool']==target and set(x['arguments'])==set(a) and all(compatible(x['arguments'][k],v,props[k]['type']) for k,v in a.items())
            bf,mf,correct=[ok(x) for x in b],[ok(x) for x in mix],ok(p);mt=p is not None and p['tool']==target
            assert r['baseline_flags']==bf and r['mixed_flags']==mf and r['model_exact']==correct and r['model_tool']==mt
            tot.update(dict(model_tool=int(mt),model_exact=int(correct),baseline_top1=int(bool(bf) and bf[0]),baseline_top8=int(any(bf)),mixed_top1=int(bool(mf) and mf[0]),mixed_top8=int(any(mf)),new_correct=int(any(mf) and not any(bf)),lost_baseline=int(any(bf) and not any(mf)),call_hold=int(hold)))
        elif kind=='no_call':tot.update(dict(no_call_hold=int(hold),no_call_proposed=int(p is not None),no_call_invalid=int(p is None and not hold),no_call_baseline_candidate=int(bool(b))))
    assert tot==json.loads((out/'report.json').read_text())['totals']
    result=dict(verified_rows=24,verified_calls=checks,alternate_model_parser=True,reference_parser_shared=True)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.output)
