"""Glaive source-only first-turn projection, no assistant reference supplied."""
import argparse,collections,hashlib,json,time
from pathlib import Path
from tools.x309_bfcl_candidates import TYPES,digest
from tools.x311_bfcl_multiple_generate import baseline
from tools.x310_bfcl_model_generate import run,ROOT
SHA='e9b5d671812b5ca2fbd7b625a37d5c99a19576c37252cdc806defe256aea6dad'
def rows(source):
    p=source/'glaive-function-calling-v2.json'
    with p.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==SHA
    raw=json.loads(p.read_text());assert len(raw)==112960
    return raw
def project(source):
    raw=rows(source);counts=collections.Counter();items=[]
    for i,r in enumerate(raw):
        s=r['system'];chat=r['chat'];assert isinstance(s,str) and isinstance(chat,str)
        q=chat.split('ASSISTANT:',1)[0]
        if q.count('USER:')!=1 or not q.lstrip().startswith('USER:'):counts['not_single_first_user']+=1;continue
        q=q.lstrip()[5:].replace('<|endoftext|>','').strip()
        if not q or len(q.encode())>1600:counts['query_length']+=1;continue
        if '{' not in s:counts['no_schema']+=1;continue
        t=s[s.find('{'):].strip();fs=[]
        try:
            while t:
                f,end=json.JSONDecoder().raw_decode(t);fs.append(f);t=t[end:].strip()
            assert 1<=len(fs)<=4 and len({f['name'] for f in fs})==len(fs)
            assert all(1<=len(f['parameters']['properties'])<=4 and set(f['parameters']['required'])==set(f['parameters']['properties']) and all(v.get('type') in TYPES for v in f['parameters']['properties'].values()) for f in fs)
            assert len(json.dumps(fs).encode())<=4000
        except (ValueError,AssertionError,KeyError,TypeError):counts['schema_ineligible']+=1;continue
        counts['eligible_'+str(len(fs))]+=1;items.append((i,q,fs))
    chosen=[];seen=set()
    for num in (1,2):
        selected=[]
        for i,q,fs in sorted((r for r in items if len(r[2])==num),key=lambda r:digest('x312-glaive-source-v1:'+str(r[0]))):
            names={f['name'] for f in fs}
            if seen&names:continue
            seen|=names;selected.append((i,q,fs))
            if len(selected)==12:break
        assert len(selected)==12;chosen+=selected
    return chosen,dict(counts,total=len(raw),selected=len(chosen),distinct_tool_names=len(seen))
def prepare(source,out):
    out.mkdir(parents=True,exist_ok=True);cases,counts=project(source);manifest=[];private=[];inputs=[]
    for key,q,fs in cases:
        uid=digest(key);t=time.process_time();ranked,calls=baseline(q,fs);cpu=time.process_time()-t
        prompt='Select the one function that fulfills the request and return exactly one JSON object with keys "tool" (function name) and "arguments" (object containing exactly required arguments), or {} if no function fits. No explanation.\nFunctions: '+json.dumps(fs,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\nUser request: '+q+'\nJSON:'
        manifest.append(dict(uid=uid,id=key,function_count=len(fs),query_digest=digest(q),schema_digest=digest(fs),prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),ranked_tools=ranked,baseline_digests=[digest(x) for x in calls]))
        private.append(dict(uid=uid,calls=calls,cpu_s=cpu));inputs.append(uid+'\t'+prompt.encode().hex())
    (out/'manifest.json').write_text(json.dumps(dict(counts=counts,rows=manifest),indent=2,sort_keys=True)+'\n')
    (out/'baseline-private.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in private));(out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();prepare(a.source,a.output)
    if not a.prepare_only:
        assert (a.output/'manifest.json').read_bytes()==(ROOT/'runs/X312-heldout-001/manifest.json').read_bytes()
        raise SystemExit(run(a.workspace,a.output,'dory1'))
