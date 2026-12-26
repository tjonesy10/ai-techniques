"""Matched one-tool source-only BFCL live relevance vs irrelevance; no references."""
import argparse,hashlib,json
from pathlib import Path
from tools.x271_model_probe import ROOT
from tools.x309_bfcl_candidates import TYPES,digest,load_questions
from tools.x310_bfcl_model_generate import run
from tools.x314_glaive_abstention_generate import ARMS,DIRECT,EVIDENCE
IRREL_SHA='0d259e1c3ab6ba06c2a51911e2f49ecaa2eac3723a4a14f183a7687955e61338'
SALT='x316-bfcl-one-tool-abstention-v1:'
def project(src,live):
    old=json.loads((ROOT/'runs/X310-dev-001/manifest.json').read_text())
    seen={f['name'] for split in ('simple','live_simple') for i,q,f in load_questions(src,split)[0] if i in {r['id'] for r in old}}
    # Exclude prior X310 exact tool names, as well as old ids; unrelated historic
    # BFCL lexical-only candidates are not claimed to be unseen benchmark rows.
    prior=len(seen);p=live/'irrelevance.json';assert hashlib.sha256(p.read_bytes()).hexdigest()==IRREL_SHA
    irre=[]
    for r in map(json.loads,p.read_text().splitlines()):
        try:
            fs=r['function'];assert len(fs)==len(r['question'])==len(r['question'][0])==1
            f=fs[0];msg=r['question'][0][0];q=msg['content'];props=f['parameters']['properties']
            assert msg['role']=='user' and isinstance(q,str) and len(q.encode())<=1600
            assert 1<=len(props)<=4 and set(props)==set(f['parameters']['required']) and all(v.get('type') in TYPES for v in props.values())
            assert len(json.dumps(fs).encode())<=4000
        except (AssertionError,KeyError,TypeError,AttributeError):continue
        if f['name'] not in seen:irre.append((r['id'],q,[f]))
    rel=[(i,q,[f]) for i,q,f in load_questions(src,'live_simple')[0] if f['name'] not in seen and len(json.dumps([f]).encode())<=4000]
    selected=[];counts={'prior_names':prior,'eligible_relevant':len(rel),'eligible_irrelevant':len(irre)}
    # Smallest source cohort first, disjoint function names throughout selection.
    for cohort,rows in [('irrelevant',irre),('relevant',rel)]:
        chosen=[]
        for i,q,fs in sorted(rows,key=lambda r:digest(SALT+cohort+':'+r[0])):
            if fs[0]['name'] in seen:continue
            seen.add(fs[0]['name']);chosen.append((cohort,i,q,fs))
            if len(chosen)==12:break
        assert len(chosen)==12,(cohort,len(chosen))
        selected+=chosen
    # Interleave cohorts, and reverse prompt arm order on alternating rows.
    selected=[r for pair in zip(selected[:12],selected[12:]) for r in pair]
    counts.update(selected=24,new_tool_names=len(seen)-prior)
    return selected,counts
def prepare(src,live,out):
    out.mkdir(parents=True,exist_ok=True);cases,counts=project(src,live);m=[];inputs=[]
    for j,(cohort,key,q,fs) in enumerate(cases):
        for arm in (ARMS if (j//2+j%2)%2==0 else ARMS[::-1]):
            uid=digest([cohort,key,arm]);prefix=DIRECT if arm=='direct' else EVIDENCE
            prompt=prefix+'\nFunctions: '+json.dumps(fs,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\nUser request: '+q+'\nJSON:'
            m.append(dict(uid=uid,id=key,cohort=cohort,arm=arm,query_digest=digest(q),schema_digest=digest(fs),prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest()))
            inputs.append(uid+'\t'+prompt.encode().hex())
    assert len(m)==48
    (out/'manifest.json').write_text(json.dumps(dict(counts=counts,rows=m),indent=2,sort_keys=True)+'\n')
    (out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--live',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();prepare(a.source,a.live,a.output)
    if not a.prepare_only:
        assert (a.output/'manifest.json').read_bytes()==(ROOT/'runs/X316-heldout-001/manifest.json').read_bytes()
        raise SystemExit(run(a.workspace,a.output,'dory1'))
