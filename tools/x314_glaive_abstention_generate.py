"""Fresh source-only paired prompt test; no reference text in candidate input."""
import argparse,collections,hashlib,json
from pathlib import Path
from tools.x312_glaive_generate import rows,ROOT
from tools.x309_bfcl_candidates import TYPES,digest
from tools.x310_bfcl_model_generate import run
ARMS=('direct','evidence')
DIRECT='Select the one function that fulfills the request and return exactly one JSON object with keys "tool" (function name) and "arguments" (object containing exactly required arguments), or {} if no function fits. No explanation.'
EVIDENCE=DIRECT+' Return {} whenever the request is ambiguous or any required argument value must be guessed. A fully specified information-seeking question may justify a suitable function; conversational or incomplete requests do not. Use only values supported by the current user request; never invent missing values.'
def project(source):
    raw=rows(source);old=json.loads((ROOT/'runs/X312-heldout-001/manifest.json').read_text())['rows']
    excluded={r['id'] for r in old};seen={t for r in old for t in r['ranked_tools']};counts=collections.Counter();items=[]
    for i,r in enumerate(raw):
        if i in excluded:continue
        s=r['system'];chat=r['chat'];q=chat.split('ASSISTANT:',1)[0]
        if q.count('USER:')!=1 or not q.lstrip().startswith('USER:'):continue
        q=q.lstrip()[5:].replace('<|endoftext|>','').strip()
        if not q or len(q.encode())>1600 or '{' not in s:continue
        t=s[s.find('{'):].strip();fs=[]
        try:
            while t:
                f,end=json.JSONDecoder().raw_decode(t);fs.append(f);t=t[end:].strip()
            assert len(fs) in (1,2) and len({f['name'] for f in fs})==len(fs)
            assert all(1<=len(f['parameters']['properties'])<=4 and set(f['parameters']['required'])==set(f['parameters']['properties']) and all(v.get('type') in TYPES for v in f['parameters']['properties'].values()) for f in fs)
            assert len(json.dumps(fs).encode())<=4000
        except (ValueError,AssertionError,KeyError,TypeError):continue
        if seen&{f['name'] for f in fs}:continue
        counts['eligible_'+str(len(fs))]+=1;items.append((i,q,fs))
    chosen=[]
    for num in (1,2):
        selected=[]
        for i,q,fs in sorted((r for r in items if len(r[2])==num),key=lambda r:digest('x314-glaive-abstention-v1:'+str(r[0]))):
            names={f['name'] for f in fs}
            if seen&names:continue
            seen|=names;selected.append((i,q,fs))
            if len(selected)==12:break
        assert len(selected)==12;chosen+=selected
    return chosen,dict(counts,total=len(raw),selected=24,prior_names=36,new_names=len(seen)-36)
def prepare(source,out):
    out.mkdir(parents=True,exist_ok=True);cases,counts=project(source);manifest=[];inputs=[]
    for j,(key,q,fs) in enumerate(cases):
        for arm in (ARMS if j%2==0 else ARMS[::-1]):
            uid=digest([key,arm]);prefix=DIRECT if arm=='direct' else EVIDENCE
            prompt=prefix+'\nFunctions: '+json.dumps(fs,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\nUser request: '+q+'\nJSON:'
            manifest.append(dict(uid=uid,id=key,arm=arm,function_count=len(fs),query_digest=digest(q),schema_digest=digest(fs),prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest()))
            inputs.append(uid+'\t'+prompt.encode().hex())
    assert len(manifest)==48
    (out/'manifest.json').write_text(json.dumps(dict(counts=counts,rows=manifest),indent=2,sort_keys=True)+'\n')
    (out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();prepare(a.source,a.output)
    if not a.prepare_only:
        assert (a.output/'manifest.json').read_bytes()==(ROOT/'runs/X314-heldout-001/manifest.json').read_bytes()
        raise SystemExit(run(a.workspace,a.output,'dory1'))
