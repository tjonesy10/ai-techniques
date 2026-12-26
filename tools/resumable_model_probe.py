"""Run immutable input shards; never merge incomplete or mismatched model receipts.

The existing model harnesses verify pinned model/runtime and record each process.
Sharding repeats startup, so it is a different execution profile; preregister it.
Local working directory includes private inputs/outputs: do not publish it wholesale.
"""
import argparse,fcntl,hashlib,json,math,os,time
from pathlib import Path
from tools.x271_model_probe import ROOT,STATES
from tools.x310_bfcl_model_generate import run as run_json
from tools.x272_openbook_probe import run as run_choice

def sha(b):return hashlib.sha256(b).hexdigest()
def encoded(x):return (json.dumps(x,sort_keys=True,indent=2)+'\n').encode()
def persist(path,b):
    tmp=path.with_name(path.name+'.tmp')
    with tmp.open('wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path)
def split_input(path,size,kind,backend):
    raw=path.read_bytes();lines=raw.splitlines();assert lines and size>0 and kind in ('json','choice') and backend in STATES
    ids=[];parts=[]
    for i in range(0,len(lines),size):
        chunk=lines[i:i+size];keys=[]
        for line in chunk:
            key,sep,content=line.partition(b'\t');assert key and sep and content
            keys.append(key.decode())
        ids+=keys;block=b'\n'.join(chunk)+b'\n'
        parts.append(dict(index=len(parts),ids=keys,input_sha256=sha(block)))
    assert len(set(ids))==len(ids)
    scripts=['tools/x271_model_probe.py', 'tools/x310_bfcl_model_generate.py','tools/x310_json_probe.cpp'] if kind=='json' else ['tools/x271_model_probe.py','tools/x272_openbook_probe.py','tools/model_probe.cpp']
    return dict(kind=kind,backend=backend,backend_pin=list(STATES[backend]),shard_size=size,input_sha256=sha(raw),rows=len(ids),shards=parts,implementation={s:sha((ROOT/s).read_bytes()) for s in scripts}),lines

def paths(attempt,plan):
    backend=plan['backend'];suffix='-private.tsv' if plan['kind']=='json' else '.tsv'
    return attempt/(backend+suffix),attempt/(backend+'.receipt.json')

def validate(attempt,plan,shard):
    inp=attempt/'inputs.tsv';assert sha(inp.read_bytes())==shard['input_sha256']
    data,receipt=paths(attempt,plan);r=json.loads(receipt.read_text());assert r['exit']==0
    for k in ('cpu_s','wall_s','peak_rss_kib'):assert isinstance(r[k],(int,float)) and math.isfinite(r[k]) and r[k]>=0
    lines=data.read_bytes().splitlines();assert lines
    load=lines[0].split(b'\t');assert len(load)==3 and load[0]==b'LOAD'
    assert all(math.isfinite(float(x)) and float(x)>=0 for x in load[1:])
    keys=[]
    for line in lines[1:]:
        fields=line.decode().split('\t');assert len(fields)==(7 if plan['kind']=='json' else 6)
        keys.append(fields[0]);assert int(fields[1])>0;bytes.fromhex(fields[2])
        if plan['kind']=='json':assert int(fields[3])>=0 and fields[4]
        else:assert fields[3] in tuple('ABCD')
        assert all(math.isfinite(float(x)) and float(x)>=0 for x in fields[-2:])
    assert keys==shard['ids']
    return dict(output_sha256=sha(data.read_bytes()),receipt_sha256=sha(receipt.read_bytes()),rows=len(keys)),r,lines

def completed(state,plan,shard):
    folder=state/f"shard-{shard['index']:04d}";mark=folder/'accepted.json'
    if not mark.exists():return None
    a=json.loads(mark.read_text());name=a['attempt'];assert name.startswith('attempt-') and name[8:].isdigit()
    attempt=folder/name;digest,receipt,lines=validate(attempt,plan,shard);assert a==dict(attempt=name,**digest)
    return receipt,lines

def advance(input_path,state,workspace,kind,backend,size,runner=None,merge_to=None):
    state.mkdir(parents=True,exist_ok=True)
    with (state/'lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        plan,lines=split_input(input_path,size,kind,backend)
        pp=state/'plan.json'
        if pp.exists():assert json.loads(pp.read_text())==plan,'immutable plan mismatch'
        else:persist(pp,encoded(plan))
        for shard in plan['shards']:
            if completed(state,plan,shard) is not None:continue
            folder=state/f"shard-{shard['index']:04d}";folder.mkdir(exist_ok=True)
            existing=[int(p.name[8:]) for p in folder.glob('attempt-*') if p.is_dir() and p.name[8:].isdigit()]
            attempt=folder/f'attempt-{max(existing,default=0)+1:04d}';attempt.mkdir()
            offset=shard['index']*size;persist(attempt/'inputs.tsv',b'\n'.join(lines[offset:offset+size])+b'\n')
            persist(attempt/'started.json',encoded({'started_unix_s':time.time()}))
            call=runner or (run_json if kind=='json' else run_choice)
            rc=call(workspace,attempt,backend)
            if rc!=0:return dict(status='failed_shard',shard=shard['index'],exit=rc)
            digest,_,_=validate(attempt,plan,shard)
            persist(folder/'accepted.json',encoded(dict(attempt=attempt.name,**digest)))
            return dict(status='accepted_shard',shard=shard['index'],rows=digest['rows'])
        # The plan is complete; only now may a scorer-compatible file be exported.
        if merge_to is None:return dict(status='complete',shards=len(plan['shards']),rows=plan['rows'])
        receipts=[];output=[];load_cpu=load_wall=0.;unknown=0;failed_cpu=failed_wall=0.;attempts=0
        for shard in plan['shards']:
            r,lines=completed(state,plan,shard);receipts.append(r);output+=lines[1:]
            load=lines[0].split(b'\t');load_cpu+=float(load[1]);load_wall+=float(load[2])
            folder=state/f"shard-{shard['index']:04d}";accepted=json.loads((folder/'accepted.json').read_text())['attempt']
            for a in folder.glob('attempt-*'):
                if not a.is_dir():continue
                attempts+=1
                if a.name==accepted:continue
                _,p=paths(a,plan)
                if not p.exists():unknown+=1;continue
                try:
                    f=json.loads(p.read_text());failed_cpu+=float(f['cpu_s']);failed_wall+=float(f['wall_s'])
                except (ValueError,KeyError,TypeError):unknown+=1
        assert len(output)==plan['rows']
        result=dict(exit=0,cpu_s=sum(r['cpu_s'] for r in receipts),wall_s=sum(r['wall_s'] for r in receipts),peak_rss_kib=max(r['peak_rss_kib'] for r in receipts),execution_profile='separate_shard_processes',shards=len(receipts),attempts=attempts,failed_known_cpu_s=failed_cpu,failed_known_wall_s=failed_wall,failed_unknown_cost_attempts=unknown,total_known_cpu_s=sum(r['cpu_s'] for r in receipts)+failed_cpu,timing_boundary='Successful process sums; failed known cost separate; unknown interrupted attempts prevent full lifecycle accounting.')
        merge_to.mkdir(parents=True,exist_ok=True);data,receipt=paths(merge_to,plan)
        persist(data,('LOAD\t'+str(load_cpu)+'\t'+str(load_wall)+'\n').encode()+b'\n'.join(output)+b'\n')
        persist(receipt,encoded(result))
        persist(merge_to/'shard-plan.json',encoded(plan))
        persist(merge_to/'merge-ready.json',encoded(dict(output_sha256=sha(data.read_bytes()),receipt_sha256=sha(receipt.read_bytes()),plan_sha256=sha((merge_to/'shard-plan.json').read_bytes()))))
        return dict(status='merged',**result)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--input',type=Path,required=True);p.add_argument('--state',type=Path,required=True);p.add_argument('--workspace',type=Path,required=True);p.add_argument('--kind',choices=('json','choice'),required=True);p.add_argument('--backend',choices=('dory1','inkling3'),required=True);p.add_argument('--size',type=int,default=4);p.add_argument('--merge-to',type=Path);a=p.parse_args()
    print(json.dumps(advance(a.input,a.state,a.workspace,a.kind,a.backend,a.size,merge_to=a.merge_to),sort_keys=True))
