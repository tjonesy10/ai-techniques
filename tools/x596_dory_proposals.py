"""Source-only frozen structured Dory proposal runner, without evaluator access."""
import argparse, hashlib, json, math, os, resource, subprocess, time
from pathlib import Path
from tools.x595_fresh_symbolic import sha, strict_json
ROOT=Path(__file__).resolve().parents[1]
MANIFEST=ROOT/'runs/X595-dev-001/manifest.json'
M_SHA='ca96eb72bd20e911f11ff31e496ce9b218c49cf2cb0ca6c863b724064eed151c'
WEIGHT='ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c'
REV='c7a2009584dce855eb7dece379010e89f1ceb521'
PREFIX=b'Return exactly one JSON object matching response_schema, or {} if you cannot determine the answer. Use only the provided causal story, schema and inputs. No explanation.\n'
SUFFIX=b'\nJSON:'
def write(p,o):p.write_text(json.dumps(o,sort_keys=True,indent=2,allow_nan=False)+'\n')
def digest(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def prepare(raw,out):
    if digest(MANIFEST)!=M_SHA:raise ValueError('admission manifest identity')
    out.mkdir(parents=True,exist_ok=True)
    items=[]; lines=[]
    for row in strict_json(MANIFEST.read_bytes())['items']:
        if not row['admitted']:continue
        sid=row['scene_id']; data=(raw/(sid+'.input.json')).read_bytes()
        if len(data)!=row['input_bytes'] or sha(data)!=row['input_sha256']:raise ValueError('source digest')
        if set(strict_json(data))!={'story','schema','prompt','response_schema','inputs'}:raise ValueError('source shape')
        prompt=PREFIX+data+SUFFIX
        items.append(dict(scene_id=sid,input_sha256=sha(data),prompt_sha256=sha(prompt),task_id=row['task_id'],variant=row['variant']))
        lines.append(sid+'\t'+prompt.hex())
    if len(items)!=5:raise ValueError('scene count')
    (out/'inputs.tsv').write_text('\n'.join(lines)+'\n')
    write(out/'inputs.json',dict(manifest_sha256=M_SHA,items=items,tsv_sha256=digest(out/'inputs.tsv')))
def parse(raw_hex,stop):
    def reject(c):raise ValueError('nonfinite '+c)
    def object_pairs(pairs):
        r={}
        for k,v in pairs:
            if k in r:raise ValueError('duplicate key')
            r[k]=v
        return r
    try:
        s=bytes.fromhex(raw_hex).decode('utf8','strict')
        obj=json.loads(s,object_pairs_hook=object_pairs,parse_constant=reject)
        # Reject finite-looking JSON exponents that overflow Python float.
        def finite(v):
            if isinstance(v,float) and not math.isfinite(v):raise ValueError('overflow')
            if isinstance(v,dict):
                for x in v.values():finite(x)
            if isinstance(v,list):
                for x in v:finite(x)
        finite(obj)
        if stop not in {'eog','brace'} or not isinstance(obj,dict) or not obj:return None
        return obj
    except (ValueError,UnicodeError,RecursionError):return None
def execute(workspace,out):
    model=workspace/'dory/dory-q4.gguf';runtime=workspace/'dory/llama.cpp';lib=runtime/'build/bin'
    if digest(model)!=WEIGHT or subprocess.check_output(['git','-C',str(runtime),'rev-parse','HEAD'],text=True).strip()!=REV:raise ValueError('backend identity')
    if digest(out/'inputs.tsv')!=strict_json((out/'inputs.json').read_bytes())['tsv_sha256']:raise ValueError('prompt identity')
    exe=out/'probe'
    subprocess.run(['g++','-O2','-std=c++17','-I',str(runtime/'include'),'-I',str(runtime/'ggml/include'),str(ROOT/'tools/x596_json_probe.cpp'),'-L',str(lib),'-Wl,-rpath,'+str(lib),'-lllama','-lggml','-lggml-base','-pthread','-o',str(exe)],check=True)
    spent=0
    for depth in (1,2):
        raw=out/f'raw-{depth}.tsv';log=out/f'log-{depth}.txt'
        remaining=int(4800-spent)
        if remaining<=0:break
        t=time.monotonic();before=resource.getrusage(resource.RUSAGE_CHILDREN)
        with (out/'inputs.tsv').open('rb') as stdin,raw.open('wb') as stdout,log.open('wb') as stderr:
            try:rc=subprocess.run([str(exe),str(model),str(depth)],stdin=stdin,stdout=stdout,stderr=stderr,timeout=420,
                env={'PATH':'/usr/bin:/bin:/usr/local/bin','HOME':'/tmp','TMPDIR':'/tmp','LANG':'C.UTF-8'},preexec_fn=lambda:resource.setrlimit(resource.RLIMIT_CPU,(remaining,remaining))).returncode
            except subprocess.TimeoutExpired:rc=124
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu=after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime;spent+=cpu
        write(out/f'process-{depth}.json',dict(depth=depth,exit_code=rc,wall_s=time.monotonic()-t,cpu_s=cpu,peak_child_rss_kib=after.ru_maxrss,raw_sha256=digest(raw),input_sha256=digest(out/'inputs.tsv'),weight_sha256=WEIGHT,runtime_rev=REV,probe_sha256=digest(exe),loop_lines=[l for l in log.read_text(errors='replace').splitlines() if 'num_loops' in l or 'n_loop' in l]))
def freeze(out):
    inputs=strict_json((out/'inputs.json').read_bytes())
    items=inputs['items']; ids={x['scene_id'] for x in items}
    if len(ids)!=5 or digest(out/'inputs.tsv')!=inputs['tsv_sha256']:raise ValueError('input scope')
    processes=[];rows=[]
    for depth in (1,2):
        path=out/f'process-{depth}.json';observations={}
        if path.exists():
            p=strict_json(path.read_bytes()); raw=out/f'raw-{depth}.tsv'
            if p['depth']!=depth or p['weight_sha256']!=WEIGHT or p['runtime_rev']!=REV or p['raw_sha256']!=digest(raw) or p['input_sha256']!=inputs['tsv_sha256']:raise ValueError('process identity')
            processes.append(p)
            for line in raw.read_text().splitlines():
                a=line.split('\t')
                if a[0]=='LOAD':continue
                if len(a)!=7:raise ValueError('malformed receipt')
                sid,n,h,ng,stop,cpu,wall=a
                if sid not in ids or sid in observations or stop not in {'eog','brace','cap','context'}:raise ValueError('scope or stop')
                n,ng=int(n),int(ng);cpu,wall=float(cpu),float(wall)
                if n<1 or not 0<=ng<=256 or (stop!='context' and n+256>4096) or not all(math.isfinite(x) and x>=0 for x in (cpu,wall)):raise ValueError('invalid counters')
                bytes.fromhex(h)
                observations[sid]=dict(tokens=n,generated_tokens=ng,raw_hex=h,stop=stop,cpu_s=cpu,wall_s=wall,proposal=parse(h,stop))
            if p['exit_code']==0 and set(observations)!=ids:raise ValueError('missing successful rows')
        for item in items:
            sid=item['scene_id']; row=observations.get(sid,dict(stop='not_completed',proposal=None))
            rows.append(dict(**item,depth=depth,**row))
    write(out/'proposals.json',dict(inputs=inputs,processes=processes,rows=rows,all_hold=[x['scene_id'] for x in items]))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('op',choices=['prepare','execute','freeze']);p.add_argument('out',type=Path);p.add_argument('--raw',type=Path);p.add_argument('--workspace',type=Path);a=p.parse_args()
    if a.op=='prepare':prepare(a.raw,a.out)
    elif a.op=='execute':execute(a.workspace,a.out)
    else:freeze(a.out)
