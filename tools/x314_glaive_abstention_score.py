"""Score proposal, abstention and literal evidence filter separately."""
import argparse,collections,hashlib,json,re,time,math
from pathlib import Path
from tools.x314_glaive_abstention_generate import project,ARMS
from tools.x312_glaive_generate import rows
from tools.x313_glaive_reference_replay import reparse
from tools.x312_glaive_score import equivalent,explicit_hold
from tools.x311_bfcl_multiple_score import proposed
from tools.x309_bfcl_candidates import NUMBER,digest
MODES=('direct','direct_literal','evidence','evidence_literal')
def normalized(s):return ' '.join(s.casefold().split())
def literal(value,typ,q):
    if typ=='string':
        v=normalized(value)
        return bool(v) and re.search(r'(?<!\w)'+re.escape(v)+r'(?!\w)',normalized(q)) is not None
    if typ=='boolean':
        tokens=re.findall(r'\b(true|false|yes|no)\b',q,re.I)
        return any((x.casefold() in ('true','yes'))==value for x in tokens)
    for hit in NUMBER.finditer(q):
        n=hit.group().replace(',','')
        if typ=='integer':
            if '.' not in n and int(n)==value:return True
        elif math.isclose(float(n),value,rel_tol=1e-9,abs_tol=1e-9):return True
    return False
def supported(call,q,fs):
    if call is None:return False
    props=next(f['parameters']['properties'] for f in fs if f['name']==call['tool'])
    return all(literal(v,props[k]['type'],q) for k,v in call['arguments'].items())
def score(src,out):
    orig=rows(src);cases={i:(q,fs) for i,q,fs in project(src)[0]};m=json.loads((out/'manifest.json').read_text())['rows']
    reads={l.split('\t')[0]:l.split('\t')[1:] for l in (out/'dory1-private.tsv').read_text().splitlines()[1:]}
    proc=json.loads((out/'dory1.receipt.json').read_text());assert proc['exit']==0 and len(reads)==len(m)==48 and len(cases)==24
    receipts=[];stats={k:collections.Counter() for k in MODES};cpu=collections.Counter()
    for r in m:
        i,arm,uid=r['id'],r['arm'],r['uid'];q,fs=cases[i];assert r['query_digest']==digest(q) and r['schema_digest']==digest(fs)
        kind,ref=reparse(orig[i]['chat'],fs)
        n,h,gen,stop,c,w=reads[uid];raw=bytes.fromhex(h);p=proposed(raw,fs);hold=explicit_hold(raw)
        t=time.process_time();support=supported(p,q,fs);gate_cpu=time.process_time()-t;correct=False
        if kind=='call':
            props=next(f['parameters']['properties'] for f in fs if f['name']==ref['tool']);correct=equivalent(p,ref,props)
        for mode,release in [(arm,p is not None),(arm+'_literal',p is not None and support)]:
            st=stats[mode];cpu[mode]+=float(c)+(gate_cpu if mode.endswith('_literal') else 0)
            st[kind]+=1
            if kind=='call':st.update(dict(correct=int(release and correct),wrong_call=int(release and not correct),held_call=int(not release)))
            if kind=='no_call':st.update(dict(no_call_proposed=int(release),no_call_held=int(not release)))
            st['invalid']+=p is None and not hold
            st['explicit_hold']+=hold
        receipts.append(dict(**r,reference_kind=kind,reference_digest=digest(ref) if ref else None,raw_sha256=hashlib.sha256(raw).hexdigest(),model_digest=digest(p) if p else None,valid=p is not None,explicit_hold=hold,literal_supported=support,correct_call=correct,input_tokens=int(n),generated_tokens=int(gen),stop=stop,cpu_s=float(c),wall_s=float(w),gate_cpu_s=gate_cpu))
    policies={k:dict(counts=dict(v),cpu_s=cpu[k],cpu_per_correct=cpu[k]/v['correct'] if v['correct'] else None) for k,v in stats.items()}
    base=stats['direct'];n,nc=base['call'],base['no_call'];assert n+nc+base['unscorable']==24
    gates={}
    for mode in MODES[1:]:
        s=stats[mode];assert (s['call'],s['no_call'],s['unscorable'])==(n,nc,base['unscorable'])
        gates[mode]=dict(sufficient_call=n>=8,sufficient_no_call=nc>=5,three_fewer_no_call=s['no_call_proposed']<=base['no_call_proposed']-3,no_more_wrong=s['wrong_call']<=base['wrong_call'],at_most_two_correct_lost=s['correct']>=base['correct']-2,nonincrease_cpu_limit=bool(policies[mode]['cpu_per_correct'] is not None and policies['direct']['cpu_per_correct'] is not None and policies[mode]['cpu_per_correct']<=1.25*policies['direct']['cpu_per_correct']))
    report=dict(policies=policies,gates=gates,process=proc)
    (out/'rows.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in receipts));(out/'report.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();score(a.source,a.output)
