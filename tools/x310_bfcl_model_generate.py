"""Frozen source-only greedy model proposals. Never load reference answers."""
import argparse,hashlib,json,subprocess,sys,time
from pathlib import Path
from tools.x271_model_probe import ROOT,STATES
from tools.x309_bfcl_candidates import PIN,digest,load_questions,propose
SALT="x310-source-only-proposal-v1:"
def prepare(source,out):
    out.mkdir(parents=True,exist_ok=True); manifest=[]; private=[]; inputs=[]
    for split in PIN:
        cases=load_questions(source,split)[0]
        for key,q,f in sorted(cases,key=lambda r:digest(SALT+r[0]))[:12]:
            schema=f['parameters']; exact="Return one JSON object with exactly the required argument keys and their values, or {} if the request does not specify them. No explanation.\n"
            prompt=exact+"Function: "+f['name']+"\nDescription: "+f.get('description','')+"\nParameters: "+json.dumps(schema,ensure_ascii=False,separators=(',',':'),sort_keys=True)+"\nUser request: "+q+"\nJSON:"
            uid=digest([split,key]);t=time.process_time();calls,_=propose(q,f,True);cpu=time.process_time()-t
            manifest.append(dict(uid=uid,split=split,id=key,schema_digest=digest(f),query_digest=digest(q),prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest(),baseline_digests=[digest(c) for c in calls]))
            private.append(dict(uid=uid,baseline=calls,baseline_cpu_s=cpu))
            inputs.append(uid+'\t'+prompt.encode().hex())
    assert len(manifest)==len(inputs)==24
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
    (out/'baseline-private.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in private))
    (out/'inputs.tsv').write_text('\n'.join(inputs)+'\n')
    return manifest

def run(workspace,out,backend):
    family,filename,rev,sha,loops=STATES[backend];runtime=workspace/family/'llama.cpp';weights=workspace/family/filename
    assert subprocess.check_output(['git','-C',str(runtime),'rev-parse','HEAD'],text=True).strip()==rev
    with weights.open('rb') as f:assert hashlib.file_digest(f,'sha256').hexdigest()==sha
    lib=runtime/'build/bin';exe=out/(backend+'.bin')
    subprocess.run(['g++','-O2','-std=c++17','-I',str(runtime/'include'),'-I',str(runtime/'ggml/include'),str(ROOT/'tools/x310_json_probe.cpp'),'-L',str(lib),'-Wl,-rpath,'+str(lib),'-lllama','-lggml','-lggml-base','-pthread','-o',str(exe)],check=True)
    harness="""import json,subprocess,sys,resource,time
exe,weights,loops,inp,out,log=sys.argv[1:];t=time.perf_counter()
with open(inp) as f,open(out,'w') as g,open(log,'w') as h:
    try: rc=subprocess.run([exe,weights,loops],stdin=f,stdout=g,stderr=h,timeout=1200).returncode
    except subprocess.TimeoutExpired: rc=124
r=resource.getrusage(resource.RUSAGE_CHILDREN)
print(json.dumps({'exit':rc,'wall_s':time.perf_counter()-t,'cpu_s':r.ru_utime+r.ru_stime,'peak_rss_kib':r.ru_maxrss}))
sys.exit(rc)
"""
    p=subprocess.run([sys.executable,'-c',harness,str(exe),str(weights),str(loops),str(out/'inputs.tsv'),str(out/(backend+'-private.tsv')),str(out/(backend+'.log'))],capture_output=True,text=True)
    (out/(backend+'.receipt.json')).write_text(p.stdout)
    print(backend,p.stdout,p.stderr,flush=True);return p.returncode
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--backend',choices=('dory1','inkling3'),default='dory1');p.add_argument('--prepare-only',action='store_true');a=p.parse_args()
    prepare(a.source,a.output)
    frozen=ROOT/'runs/X310-dev-001/manifest.json'
    assert (a.output/'manifest.json').read_bytes()==frozen.read_bytes(), 'frozen source manifest mismatch'
    if not a.prepare_only:raise SystemExit(run(a.workspace,a.output,a.backend))
