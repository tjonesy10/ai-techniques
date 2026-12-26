"""X214 preparer with public horizon unchanged and preregistered long fresh horizon."""
import dataclasses, enum, hashlib, json, pathlib, resource, sys

def plain(v):
    if dataclasses.is_dataclass(v):
        return {f.name:plain(getattr(v,f.name)) for f in dataclasses.fields(v)}
    if isinstance(v,enum.Enum): return v.value
    if isinstance(v,dict): return {str(k):plain(x) for k,x in v.items()}
    if isinstance(v,(tuple,list)): return [plain(x) for x in v]
    return v

def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()

def stage(source,manifest,isolated):
    import ast
    assert not isolated.exists()
    isolated.mkdir()
    allowed = {'__future__','dataclasses','enum','typing','hashlib','math','random','re','collections'}
    module_names={x[:-3].replace('/','.') for x in manifest['modules']}
    packages={'.'.join(m.split('.')[:i]) for m in module_names for i in range(1,len(m.split('.')))}
    for name,digest in manifest['modules'].items():
        src=source/name
        assert sha(src)==digest,name
        body=src.read_text()
        for n in ast.walk(ast.parse(body)):
            if isinstance(n,ast.Import): names=[x.name for x in n.names]
            elif isinstance(n,ast.ImportFrom): names=[n.module]; assert n.level==0
            else: continue
            assert all(x in allowed or x in module_names or x in packages for x in names),(name,names)
        dest=isolated/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(src.read_bytes())
        for parent in dest.parents:
            if parent==isolated:break
            (parent/'__init__.py').touch()
    sys.path.insert(0,str(isolated))

def run(source,public,manifest_path,output):
    # Limit the pure upstream execution, not the whole operating system.
    resource.setrlimit(resource.RLIMIT_AS,(1024**3,1024**3))
    resource.setrlimit(resource.RLIMIT_CPU,(120,120))
    manifest=json.loads(manifest_path.read_text())
    output.mkdir(parents=True,exist_ok=False)
    stage(source,manifest,output/'source')
    from eval_framework.benchmarks.onboarding.scenarios.generic_vendor.generate import generate_world
    from eval_framework.benchmarks.onboarding.scenarios.generic_vendor.machines.events import render_event_body, render_event_summary, render_user_request, artifact_filename
    from eval_framework.benchmarks.onboarding.kernel.queueing import QueueingKnobs
    visible=[]; truth=[]; summaries={}
    for seed in manifest['public_seeds']+manifest['fresh_seeds']:
        days=14 if seed in manifest["public_seeds"] else manifest["fresh_days"]
        world=generate_world(seed,days,QueueingKnobs(7.0,20,.7),initial_open=0)
        rows=[]; v=[]; targets=[]
        for e in world.event_stream:
            rows.append({'sequence_no':e.sequence_no,'event_id':e.event_id,'day':e.time.day,'slot':e.time.slot,'event_class':e.event_class.value,'obligation_id':e.obligation_id,'payload':plain(e.payload)})
            if e.event_class.value not in ('email','user','report_cutoff'):continue
            if e.event_class.value=='report_cutoff':
                v.append({'seed':seed,'day':e.day,'slot':e.time.slot,'class':'report_cutoff'});targets.append(None);continue
            ob=world.obligation(e.obligation_id); ev=e.machine_event
            subject=f'[{e.obligation_id}] {ob.vendor_id} - {render_event_summary(ob.family_id,ev)}'
            body=render_user_request(ob.family_id,ev,vendor_id=ob.vendor_id,obligation_id=e.obligation_id,wording_key=e.event_id) if e.event_class.value=='user' else render_event_body(ob.family_id,ev)
            files=[artifact_filename(e.obligation_id,ev.subject,ev.revision)] if ev.kind.value=='fact_received' else []
            v.append({'seed':seed,'day':e.day,'slot':e.time.slot,'class':e.event_class.value,'subject':subject if e.event_class.value=='email' else None,'body':body,'files':files})
            targets.append({'case':e.obligation_id,'family':ob.family_id,'kind':ev.kind.value,'subject':ev.subject.value if ev.subject else None,'revision':ev.revision,'epoch':ev.epoch})
        s=''.join(json.dumps(r,sort_keys=True)+'\n' for r in rows)
        if seed in manifest['public_seeds']:
            original=public/'tapes'/f'seed-{seed}.jsonl'
            assert rows==[json.loads(line) for line in original.read_text().splitlines()],f'public tape mismatch {seed}'
        p=output/f'tape-{seed}.jsonl';p.write_text(s)
        summaries[str(seed)]={'tape_rows':len(rows),'sha256':sha(p),'visible_rows':len(v),'public':seed in manifest['public_seeds']}
        visible+=v;truth+=targets
    for n,value in [('visible',visible),('truth',truth),('summary',summaries)]:
        (output/f'{n}.json').write_text(json.dumps(value,sort_keys=True)+'\n')
if __name__=='__main__':
    run(*map(pathlib.Path,sys.argv[1:]))
