"""Joint tool and argument proposal generation on unseen BFCL multiple source."""
import argparse,hashlib,json,collections,time
from pathlib import Path
from tools.x309_bfcl_candidates import TYPES,STOP,words,digest,propose
from tools.x310_bfcl_model_generate import run,ROOT
SHA='aef168155ebd74b7ac2401198b201343bc7d16d7a3d7e0d4e6d8ee82c6969b2a'
def load(source):
    p=source/'BFCL_v3_multiple.json';assert hashlib.sha256(p.read_bytes()).hexdigest()==SHA
    raw=list(map(json.loads,p.read_text().splitlines()));assert len(raw)==200 and len(set(r['id'] for r in raw))==len(raw)
    eligible=[];counts=collections.Counter()
    for r in raw:
        try:
            assert len(r['question'])==len(r['question'][0])==1 and r['question'][0][0]['role']=='user'
            fs=r['function'];q=r['question'][0][0]['content']
            assert 2<=len(fs)<=4 and isinstance(q,str) and len(q.encode())<=1600 and len(json.dumps(fs).encode())<=4000
            assert len({f['name'] for f in fs})==len(fs)
            assert all(1<=len(f['parameters']['properties'])<=4 and set(f['parameters']['required'])==set(f['parameters']['properties']) and all(v.get('type') in TYPES for v in f['parameters']['properties'].values()) for f in fs)
        except (AssertionError,KeyError,TypeError):counts['excluded']+=1;continue
        eligible.append((r['id'],q,fs))
    assert len(eligible)==23
    return eligible,dict(counts,total=len(raw),eligible=len(eligible))
def lexical(q,f):
    query=set(words(q))-STOP;name=set(words(f['name']))-STOP;desc=set(words(f.get('description','')))-STOP
    return 3*len(query&name)+len(query&desc)
def baseline(q,fs):
    ranked=sorted(fs,key=lambda f:(-lexical(q,f),f['name']));plans=[]
    for f in ranked:
        choices,_=propose(q,f,True)
        plans.append([dict(tool=f['name'],arguments=a) for a in choices])
    # Fixed round-robin candidate beam, no correct-tool information.
    calls=[p[i] for i in range(8) for p in plans if len(p)>i][:8]
    return [f['name'] for f in ranked],calls
def prepare(source,out):
    out.mkdir(parents=True,exist_ok=True);manifest=[];private=[];inputs=[]
    selected,counts=load(source)
    for key,q,fs in sorted(selected,key=lambda x:digest('x311-joint-v1:'+x[0])):
        uid=digest(key);t=time.process_time();ranked,calls=baseline(q,fs);cpu=time.process_time()-t
        prompt='Select the one function that fulfills the request and return exactly one JSON object with keys "tool" (function name) and "arguments" (object containing exactly required arguments), or {} if no function fits. No explanation.\nFunctions: '+json.dumps(fs,sort_keys=True,separators=(',',':'),ensure_ascii=False)+'\nUser request: '+q+'\nJSON:'
        manifest.append(dict(uid=uid,id=key,query_digest=digest(q),schema_digest=digest(fs),prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),ranked_tools=ranked,baseline_digests=[digest(c) for c in calls]))
        private.append(dict(uid=uid,calls=calls,cpu_s=cpu));inputs.append(uid+'\t'+prompt.encode().hex())
    (out/'manifest.json').write_text(json.dumps(dict(counts=counts,rows=manifest),indent=2,sort_keys=True)+'\n')
    (out/'baseline-private.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in private));(out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--prepare-only',action='store_true');a=p.parse_args();prepare(a.source,a.output)
    if not a.prepare_only:
        assert (a.output/'manifest.json').read_bytes()==(ROOT/'runs/X311-heldout-001/manifest.json').read_bytes()
        raise SystemExit(run(a.workspace,a.output,'dory1'))
