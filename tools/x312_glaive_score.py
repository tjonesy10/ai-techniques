"""Separate first-assistant reference parser; no calls to actual tools."""
import argparse,collections,hashlib,json
from pathlib import Path
from tools.x312_glaive_generate import rows,project
from tools.x310_bfcl_model_score import unique,typed
from tools.x311_bfcl_multiple_score import proposed
from tools.x310_bfcl_model_audit import compatible
from tools.x309_bfcl_candidates import digest
def first_reference(chat,fs):
    # Only first assistant response, no later turn or tool response available.
    if 'ASSISTANT:' not in chat:return 'unscorable',None
    response=chat.split('ASSISTANT:',1)[1]
    for sep in ('<|endoftext|>','\nUSER:','\nFUNCTION RESPONSE:','\nASSISTANT:'):
        response=response.split(sep,1)[0]
    marker='<functioncall>'
    if marker not in response:return ('no_call',None) if response.strip() else ('unscorable',None)
    if response.count(marker)!=1:return 'unscorable',None
    try:
        d,_=json.JSONDecoder(object_pairs_hook=unique).raw_decode(response.split(marker,1)[1].lstrip())
        assert type(d)is dict and set(d)=={'name','arguments'} and type(d['name'])is str
        a=d['arguments'];a=json.loads(a,object_pairs_hook=unique) if type(a)is str else a
        props=next(f['parameters']['properties'] for f in fs if f['name']==d['name'])
        assert type(a)is dict and set(a)==set(props) and all(typed(v,props[k]['type']) for k,v in a.items())
        return 'call',dict(tool=d['name'],arguments=a)
    except (ValueError,AssertionError,StopIteration,TypeError,OverflowError):return 'unscorable',None
def explicit_hold(raw):
    try:
        data,_=json.JSONDecoder(object_pairs_hook=unique).raw_decode(raw.decode().lstrip())
        return data=={}
    except (ValueError,UnicodeError):return False
def equivalent(call,target,props):
    if call is None or target is None or call['tool']!=target['tool']:return False
    a,b=call['arguments'],target['arguments'];return set(a)==set(b)==set(props) and all(compatible(a[k],b[k],props[k]['type']) for k in props)
def score(src,out):
    original=rows(src);cases={i:(q,fs) for i,q,fs in project(src)[0]};m=json.loads((out/'manifest.json').read_text())['rows']
    bs={r['uid']:r for r in map(json.loads,(out/'baseline-private.jsonl').read_text().splitlines())}
    reads={l.split('\t')[0]:l.split('\t')[1:] for l in (out/'dory1-private.tsv').read_text().splitlines()[1:]}
    proc=json.loads((out/'dory1.receipt.json').read_text());assert proc['exit']==0 and len(reads)==len(cases)==len(m)==len(bs)==24
    results=[];tot=collections.Counter();total_cpu=0.;base_cpu=0.
    for r in m:
        i,uid=r['id'],r['uid'];q,fs=cases[i];assert r['query_digest']==digest(q) and r['schema_digest']==digest(fs)
        kind,ref=first_reference(original[i]['chat'],fs)
        n,h,gen,stop,c,w=reads[uid];raw=bytes.fromhex(h);p=proposed(raw,fs);hold=explicit_hold(raw)
        b=bs[uid]['calls'];assert [digest(x) for x in b]==r['baseline_digests'];mix=b if p is None else ([p]+[x for x in b if digest(x)!=digest(p)])[:8]
        total_cpu+=float(c);base_cpu+=bs[uid]['cpu_s']
        item=dict(**r,reference_kind=kind,reference_digest=digest(ref) if ref else None,raw_sha256=hashlib.sha256(raw).hexdigest(),model_digest=digest(p) if p else None,valid_model=p is not None,explicit_hold=hold,mixed_digests=[digest(x) for x in mix],input_tokens=int(n),generated_tokens=int(gen),stop=stop,cpu_s=float(c),wall_s=float(w))
        tot[kind]+=1
        if kind=='call':
            props=next(f['parameters']['properties'] for f in fs if f['name']==ref['tool'])
            bf=[equivalent(x,ref,props) for x in b];mf=[equivalent(x,ref,props) for x in mix];pc=equivalent(p,ref,props)
            tot.update(dict(model_tool=int(p is not None and p['tool']==ref['tool']),model_exact=int(pc),baseline_top1=int(bool(bf) and bf[0]),baseline_top8=int(any(bf)),mixed_top1=int(bool(mf) and mf[0]),mixed_top8=int(any(mf)),new_correct=int(any(mf) and not any(bf)),lost_baseline=int(any(bf) and not any(mf)),call_hold=int(hold)))
            item.update(baseline_flags=bf,mixed_flags=mf,model_exact=pc,model_tool=p is not None and p['tool']==ref['tool'])
        elif kind=='no_call':
            tot.update(dict(no_call_hold=int(hold),no_call_proposed=int(p is not None),no_call_invalid=int(p is None and not hold),no_call_baseline_candidate=int(bool(b))))
        results.append(item)
    n=tot['call'];nc=tot['no_call'];assert n+nc+tot['unscorable']==24
    gates=dict(min_callable=n>=16,half=n>0 and tot['mixed_top8']>=.5*n,five_new=tot['new_correct']>=5,no_loss=tot['lost_baseline']==0,no_top1_loss=tot['mixed_top1']>=tot['baseline_top1'],cpu_budget=tot['mixed_top8']>0 and (total_cpu+base_cpu)/tot['mixed_top8']<=90)
    report=dict(totals=dict(tot),gates=gates,model_cpu_s=total_cpu,baseline_cpu_s=base_cpu,process=proc,cpu_per_correct=(total_cpu+base_cpu)/tot['mixed_top8'] if tot['mixed_top8'] else None)
    (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');(out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in results));print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();score(a.source,a.output)
