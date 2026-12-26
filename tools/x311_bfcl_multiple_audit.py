"""Alternate object scan and independent call-label audit."""
import argparse,collections,hashlib,json
from pathlib import Path
from tools.x311_bfcl_multiple_generate import load,baseline
from tools.x311_bfcl_multiple_score import SHA
from tools.x310_bfcl_model_audit import scan,compatible
from tools.x309_bfcl_candidates import digest
def proposal(raw,tools):
    ret=scan(raw,{'tool':{'type':'string'},'arguments':{'type':'object'}})
    if ret is None or ret['tool'] not in tools or not isinstance(ret['arguments'],dict):return None
    # Independent scan checks nested argument object types and required keys.
    d=ret['arguments'];props=tools[ret['tool']]
    parsed=scan(json.dumps(d,ensure_ascii=False).encode(),props)
    return ret if parsed==d else None
def main(source,out):
    refsfile=source/'possible_answer/BFCL_v3_multiple.json';assert hashlib.sha256(refsfile.read_bytes()).hexdigest()==SHA
    refs={r['id']:r['ground_truth'] for r in map(json.loads,refsfile.read_text().splitlines())}
    cases=sorted(load(source)[0],key=lambda x:digest('x311-joint-v1:'+x[0]));m=json.loads((out/'manifest.json').read_text())['rows']
    rs=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()));raw={r.split('\t')[0]:r.split('\t')[1:] for r in (out/'dory1-private.tsv').read_text().splitlines()[1:]};prompts=dict(x.split('\t') for x in (out/'inputs.tsv').read_text().splitlines())
    assert len(rs)==len(cases)==len(m)==len(raw)==len(prompts)==23
    counts=collections.Counter();checks=0
    for (key,q,fs),r,frozen in zip(cases,rs,m):
        uid=digest(key);assert r['uid']==uid and all(r[k]==v for k,v in frozen.items())
        assert r['query_digest']==digest(q) and r['schema_digest']==digest(fs)
        assert hashlib.sha256(bytes.fromhex(prompts[uid])).hexdigest()==r['prompt_sha256']
        ranked,b=baseline(q,fs);assert [digest(x) for x in b]==r['baseline_digests'] and ranked==r['ranked_tools']
        n,h,gen,stop,c,w=raw[uid];data=bytes.fromhex(h);assert r['raw_sha256']==hashlib.sha256(data).hexdigest()
        assert (r['input_tokens'],r['generated_tokens'],r['stop'],r['cpu_s'],r['wall_s'])==(int(n),int(gen),stop,float(c),float(w))
        tools={f['name']:f['parameters']['properties'] for f in fs};p=proposal(data,tools)
        assert r['model_valid']==(p is not None) and r['model_digest']==(digest(p) if p is not None else None)
        mixed=b if p is None else ([p]+[x for x in b if digest(x)!=digest(p)])[:8];assert [digest(x) for x in mixed]==r['mixed_digests']
        g=refs[key];excluded=len(g)!=1 or len(g[0])!=1
        if not excluded:
            target,v=next(iter(g[0].items()));excluded=target not in tools or set(v)!=set(tools[target]) or not all(isinstance(a,list) and a for a in v.values())
        assert r['reference_excluded']==excluded
        if excluded:counts['reference_excluded']+=1;continue
        def ok(call):
            nonlocal checks
            checks+=1
            if call['tool']!=target:return False
            return set(call['arguments'])==set(v) and all(any(compatible(call['arguments'][k],a,tools[target][k]['type']) for a in v[k]) for k in v)
        bf=[ok(x) for x in b];mf=[ok(x) for x in mixed];correct=p is not None and ok(p)
        assert r['baseline_flags']==bf and r['mixed_flags']==mf and r['model_exact']==correct
        assert r['base_tool_correct']==(ranked[0]==target) and r['model_tool_correct']==(p is not None and p['tool']==target)
        counts.update(dict(n=1,valid=int(p is not None),model_tool=int(p is not None and p['tool']==target),model_exact=int(correct),base_tool=int(ranked[0]==target),base_top1=int(bool(bf) and bf[0]),base_top8=int(any(bf)),mixed_top1=int(bool(mf) and mf[0]),mixed_top8=int(any(mf)),new_correct=int(any(mf) and not any(bf)),lost_baseline=int(any(bf) and not any(mf))))
    assert counts==json.loads((out/'report.json').read_text())['totals']
    result=dict(verified_rows=len(rs),verified_calls=checks,alternate_parser=True)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();main(a.source,a.output)
