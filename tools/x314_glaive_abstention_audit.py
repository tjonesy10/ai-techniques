"""Independent alternate model and reference parsers, source-evidence checks."""
import argparse,collections,hashlib,json,math,re
from pathlib import Path
from tools.x314_glaive_abstention_generate import project
from tools.x312_glaive_generate import rows
from tools.x313_glaive_reference_replay import reparse,tokenize_envelope
from tools.x311_bfcl_multiple_audit import proposal as alt_proposal
from tools.x312_glaive_score import explicit_hold
from tools.x310_bfcl_model_audit import compatible
from tools.x309_bfcl_candidates import digest,NUMBER
def wordch(c):return c=='_' or c.isalnum()
def contains(value,typ,q):
    if typ=='string':
        s=' '.join(q.casefold().split());v=' '.join(value.casefold().split())
        if not v:return False
        for start in range(len(s)-len(v)+1):
            end=start+len(v)
            if s[start:end]==v and (start==0 or not wordch(s[start-1])) and (end==len(s) or not wordch(s[end])):return True
        return False
    if typ=='boolean':return any(compatible(value,{'true':True,'false':False,'yes':True,'no':False}[x],typ) for x in re.findall(r'\b(?:true|false|yes|no)\b',q.casefold()))
    for t in NUMBER.findall(q):
        t=t.replace(',','')
        if typ=='integer':
            if '.' not in t and int(t)==value:return True
        elif abs(float(t)-value)<=max(1e-9,1e-9*abs(float(t)),1e-9*abs(value)):return True
    return False
def audit(src,out):
    orig=rows(src);cases={i:(q,fs) for i,q,fs in project(src)[0]};m=json.loads((out/'manifest.json').read_text())['rows']
    raws={l.split('\t')[0]:l.split('\t')[1:] for l in (out/'dory1-private.tsv').read_text().splitlines()[1:]};prompts=dict(l.split('\t') for l in (out/'inputs.tsv').read_text().splitlines());rs=list(map(json.loads,(out/'rows.jsonl').read_text().splitlines()))
    assert len(m)==len(raws)==len(prompts)==len(rs)==48
    totals=collections.defaultdict(collections.Counter);costs=collections.Counter();checks=0
    for r,frozen in zip(rs,m):
        assert all(r[k]==v for k,v in frozen.items());i,arm,uid=r['id'],r['arm'],r['uid'];q,fs=cases[i]
        assert r['schema_digest']==digest(fs) and r['query_digest']==digest(q) and hashlib.sha256(bytes.fromhex(prompts[uid])).hexdigest()==r['prompt_sha256']
        n,h,gen,stop,c,w=raws[uid];raw=bytes.fromhex(h);assert hashlib.sha256(raw).hexdigest()==r['raw_sha256']
        assert (r['input_tokens'],r['generated_tokens'],r['stop'],r['cpu_s'],r['wall_s'])==(int(n),int(gen),stop,float(c),float(w))
        tools={f['name']:f['parameters']['properties'] for f in fs};p=alt_proposal(raw,tools);hold=explicit_hold(raw)
        assert r['valid']==(p is not None) and r['explicit_hold']==hold and r['model_digest']==(digest(p) if p else None)
        evidence=False
        if p:
            props=tools[p['tool']];flags=[contains(v,props[k]['type'],q) for k,v in p['arguments'].items()];checks+=len(flags);evidence=all(flags)
        assert r['literal_supported']==evidence
        kind,ref=reparse(orig[i]['chat'],fs,tokenize_envelope);assert r['reference_kind']==kind and r['reference_digest']==(digest(ref) if ref else None)
        correct=False
        if kind=='call' and p is not None and p['tool']==ref['tool']:
            props=tools[ref['tool']];a,b=p['arguments'],ref['arguments'];correct=set(a)==set(b) and all(compatible(a[k],v,props[k]['type']) for k,v in b.items())
        assert r['correct_call']==correct
        for mode,release in [(arm,p is not None),(arm+'_literal',p is not None and evidence)]:
            st=totals[mode];st[kind]+=1;costs[mode]+=float(c)+(r['gate_cpu_s'] if mode.endswith('_literal') else 0)
            if kind=='call':st.update(dict(correct=int(release and correct),wrong_call=int(release and not correct),held_call=int(not release)))
            elif kind=='no_call':st.update(dict(no_call_proposed=int(release),no_call_held=int(not release)))
            st['invalid']+=p is None and not hold;st['explicit_hold']+=hold
    report=json.loads((out/'report.json').read_text())
    for mode,total in totals.items():
        assert report['policies'][mode]['counts']==total and abs(report['policies'][mode]['cpu_s']-costs[mode])<1e-6
    result=dict(verified_rows=48,verified_policy_decisions=96,verified_literal_fields=checks,alternate_model_and_reference_envelope=True)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.output)
