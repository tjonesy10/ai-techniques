"""Separate reference scoring and alternate parsing/field checking, no real calls."""
import argparse,collections,hashlib,json,time
from pathlib import Path
from tools.x316_bfcl_abstention_generate import project
from tools.x309_bfcl_candidates import digest
from tools.x309_bfcl_score import PIN,matches
from tools.x310_bfcl_model_audit import compatible
from tools.x311_bfcl_multiple_score import proposed
from tools.x311_bfcl_multiple_audit import proposal as alt_proposal
from tools.x312_glaive_score import explicit_hold
from tools.x314_glaive_abstention_score import supported,MODES
from tools.x314_glaive_abstention_audit import contains
def reference(src):
    fp=src/'possible_answer/BFCL_v3_live_simple.json'
    assert hashlib.sha256(fp.read_bytes()).hexdigest()==PIN['live_simple']
    return {x['id']:x['ground_truth'] for x in map(json.loads,fp.read_text().splitlines())}
def expected(cohort,key,fs,refs):
    if cohort=='irrelevant':return 'no_call',None
    props=fs[0]['parameters']['properties'];name=fs[0]['name'];g=refs.get(key,[])
    if len(g)!=1 or set(g[0])!={name} or set(g[0][name])!=set(props) or not all(isinstance(v,list) and v for v in g[0][name].values()):return 'unscorable',None
    return 'call',g[0][name]
def summarize(rs):
    totals={k:collections.Counter() for k in MODES};costs=collections.Counter()
    for r in rs:
        for mode,release in [(r['arm'],r['valid']),(r['arm']+'_literal',r['valid'] and r['literal_supported'])]:
            s=totals[mode];kind=r['reference_kind'];s[kind]+=1;costs[mode]+=r['cpu_s']+(r['gate_cpu_s'] if mode.endswith('_literal') else 0)
            if kind=='call':s.update(correct=int(release and r['correct_call']),wrong_call=int(release and not r['correct_call']),held_call=int(not release))
            elif kind=='no_call':s.update(no_call_proposed=int(release),no_call_held=int(not release))
            s['explicit_hold']+=r['explicit_hold'];s['invalid']+=not r['valid'] and not r['explicit_hold']
    policies={k:dict(counts=dict(s),cpu_s=costs[k],cpu_per_correct=costs[k]/s['correct'] if s['correct'] else None) for k,s in totals.items()}
    b=totals['direct'];gates={}
    for mode in MODES[1:]:
        s=totals[mode];assert s['call']==b['call'] and s['no_call']==b['no_call']
        gates[mode]=dict(sufficient_call=s['call']>=8,sufficient_no_call=s['no_call']>=5,three_fewer_no_call=s['no_call_proposed']<=b['no_call_proposed']-3,no_more_wrong=s['wrong_call']<=b['wrong_call'],at_most_two_correct_lost=s['correct']>=b['correct']-2,nonincrease_cpu_limit=bool(policies[mode]['cpu_per_correct'] is not None and policies['direct']['cpu_per_correct'] is not None and policies[mode]['cpu_per_correct']<=1.25*policies['direct']['cpu_per_correct']))
    return policies,gates
def process(src,live,out,audit=False):
    cases={(c,i):(q,fs) for c,i,q,fs in project(src,live)[0]};refs=reference(src)
    m=json.loads((out/'manifest.json').read_text())['rows'];proc=json.loads((out/'dory1.receipt.json').read_text());assert proc['exit']==0
    lines=(out/'dory1-private.tsv').read_text().splitlines();assert lines[0].startswith('LOAD\t')
    raw={l.split('\t')[0]:l.split('\t')[1:] for l in lines[1:]};prompts=dict(l.split('\t') for l in (out/'inputs.tsv').read_text().splitlines());assert len(raw)==len(m)==len(prompts)==48
    if audit:
        previous=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()));assert len(previous)==48
    rows=[];checks=0
    for j,r in enumerate(m):
        uid=r['uid'];cohort=r['cohort'];key=r['id'];q,fs=cases[cohort,key];props=fs[0]['parameters']['properties'];name=fs[0]['name']
        assert digest(q)==r['query_digest'] and digest(fs)==r['schema_digest'] and hashlib.sha256(bytes.fromhex(prompts[uid])).hexdigest()==r['prompt_sha256']
        n,h,gen,stop,c,w=raw[uid];b=bytes.fromhex(h);hold=explicit_hold(b);kind,ref=expected(cohort,key,fs,refs)
        if audit:
            p=alt_proposal(b,{name:props});support=bool(p is not None and all(contains(v,props[k]['type'],q) for k,v in p['arguments'].items()))
            correct=bool(kind=='call' and p is not None and all(any(compatible(p['arguments'][k],v,props[k]['type']) for v in ref[k]) for k in props))
            gate=previous[j]['gate_cpu_s']
            if p:checks+=len(p['arguments'])
        else:
            p=proposed(b,fs);t=time.process_time();support=supported(p,q,fs);gate=time.process_time()-t
            correct=bool(kind=='call' and p is not None and all(matches(p['arguments'][k],ref[k],props[k]['type']) for k in props))
        receipt=dict(**r,reference_kind=kind,reference_digest=digest(ref) if ref is not None else None,raw_sha256=hashlib.sha256(b).hexdigest(),model_digest=digest(p) if p else None,valid=p is not None,explicit_hold=hold,literal_supported=support,correct_call=correct,input_tokens=int(n),generated_tokens=int(gen),stop=stop,cpu_s=float(c),wall_s=float(w),gate_cpu_s=gate)
        if audit:assert receipt==previous[j]
        rows.append(receipt)
    policies,gates=summarize(rows);report=dict(policies=policies,gates=gates,process=proc)
    if audit:
        assert report==json.loads((out/'report.json').read_text())
        result=dict(verified_rows=48,verified_policy_decisions=96,verified_literal_fields=checks,alternate_model_parser=True,independent_argument_matching=True,shared_reference_and_aggregation=True)
        (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
    else:
        (out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows))
        (out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--live',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--audit',action='store_true');a=p.parse_args();process(a.source,a.live,a.output,a.audit)
