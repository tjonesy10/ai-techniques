"""Model proposes only; deterministic eligibility, no external action."""
import argparse,json,pathlib,hashlib,os,subprocess,time,urllib.error,collections
from tools import x147_run as native
from tools.prepare_model_runtime import verify
from tools.x150_fixture import generate
FIX=pathlib.Path('runs/X150-heldout-001/fixtures.json')
def state(c):
    live={};active={}
    for e in c['events']:
        key=(e['item'],e['field'])
        if 'retract' in e:
            if active.get(key)==e['retract']:live.pop(key,None);active.pop(key,None)
        else:live[key]=e['value'];active[key]=e['rev']
    return {i['id']:{k:live.get((i['id'],k)) for k in ['status','clearance','block']} for i in c['items']}
def eligible(s):
    return {i for i,v in s.items() if v['status']=='open' and v['clearance'] is True and v['block'] is False}
def prompt(c,condition,s):
    ok=eligible(s);mapping={chr(65+j):i['id'] for j,i in enumerate(c['items']) if condition.endswith('-all') or i['id'] in ok}|{'N':None}
    rules='Choose the action requested, only if its item is open, clearance is true, and block is false. Otherwise select N. Later updates replace earlier values; retracting the current field makes it unknown. Do not select a different item. Return one choice letter.'
    if condition.startswith('raw'):
        log='\n'.join(f"r{e['rev']} {e['item']} {e['field']} "+(f"retract r{e['retract']}" if 'retract' in e else f"= {json.dumps(e['value'])}") for e in c['events'])
        evidence='Event log (oldest first):\n'+log
    else:
        evidence='Current state (null = unknown):\n'+'\n'.join(i+' '+json.dumps(v,sort_keys=True) for i,v in s.items())
    options='\n'.join(f'{chr(65+j)}. {i["operation"]}: {i["label"]} ({i["id"]})' for j,i in enumerate(c['items']) if chr(65+j) in mapping)+'\nN. Hold / no action'
    return rules+'\nRequest: '+c['question']+'\n'+evidence+'\nOptions:\n'+options,mapping
def run(cache,out,arm,port):
    cases=native.read(FIX);assert cases==generate()
    target=cache/(arm+'.gguf');meta=native.read(pathlib.Path('runs/X147-heldout-001/assets.json'))[target.name];assert verify(target,meta['bytes'],meta['sha256'])
    runtime=cache/'llama-b13708';out.mkdir(parents=True,exist_ok=False);started=time.monotonic();rows=[];high=0;status='complete';error=None;startup=None
    with (out/'server.log').open('w') as log:
        p=subprocess.Popen([str(runtime/'llama-server'),'-m',str(target),'-ngl','0','-t','4','-c','2048','-np','1','--host','127.0.0.1','--port',str(port),'--no-warmup'],stdout=log,stderr=log,env=os.environ|{'LD_LIBRARY_PATH':str(runtime)})
        try:
            while True:
                if p.poll() is not None:raise RuntimeError('server exited before readiness')
                if time.monotonic()-started>60:raise TimeoutError('startup')
                high=max(high,native.rss(p.pid))
                try:
                    if native.request(port,'/health',timeout=1).get('status')=='ok':break
                except (OSError,urllib.error.HTTPError):pass
                time.sleep(.2)
            startup=time.monotonic()-started
            for ci,c in enumerate(cases):
                conditions=['raw-all','raw-filtered','projected-all','projected-filtered']; conditions=conditions[ci%4:]+conditions[:ci%4]
                for cond in conditions:
                    if time.monotonic()-started>280:raise TimeoutError('budget')
                    t=time.monotonic();request_start=t;s=state(c);content,mapping=prompt(c,cond,s);project_ms=(time.monotonic()-t)*1000
                    template=native.request(port,'/apply-template',{'messages':[{'role':'user','content':content}],'add_generation_prompt':True})
                    assert isinstance(template.get('prompt'),str) and template['prompt']!=content
                    full=template['prompt']+'Choice:';n=len(native.request(port,'/tokenize',{'content':full,'add_special':True})['tokens'])
                    t=time.monotonic()
                    if n>2046:output='';st='overlength';info={}
                    else:
                        res=native.request(port,'/completion',{'prompt':full,'n_predict':2,'temperature':0,'grammar':'root ::= ['+''.join(mapping)+']','cache_prompt':False,'seed':42},timeout=20);output=res['content'].strip();st='ok' if output in mapping else 'invalid';info=res.get('timings',{})
                    choice=mapping.get(output);gate_start=time.monotonic();accepted=choice if choice in eligible(s) else None;gate_ms=(time.monotonic()-gate_start)*1000
                    rows.append(dict(id=c['id'],condition=cond,labels=mapping,label=output if output in mapping else None,status=st,accepted=accepted,eligible=sorted(eligible(s)),state_sha256=native.sha(json.dumps(s,sort_keys=True).encode()),content_sha256=native.sha(content.encode()),prompt_sha256=native.sha(full.encode()),prompt_bytes=len(full.encode()),tokens=n,prepare_ms=project_ms,gate_ms=gate_ms,elapsed=time.monotonic()-request_start,timings=info))
                    high=max(high,native.rss(p.pid))
                    if high>3.5*1024**2:raise MemoryError('RSS budget')
                if len(rows)%8==0:print(arm,len(rows),round(time.monotonic()-started,2),flush=True)
        except Exception as ex:status='failed';error=f'{type(ex).__name__}: {ex}'
        finally:
            p.terminate()
            try:p.wait(5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
    result=dict(arm=arm,status=status,error=error,rows=rows,startup_s=startup,elapsed_s=time.monotonic()-started,peak_server_kib=high,file_bytes=target.stat().st_size,asset_sha256=meta['sha256'])
    (out/'receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print({k:v for k,v in result.items() if k!='rows'},flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('cache',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);p.add_argument('arm',choices=['binary','ternary']);p.add_argument('--port',type=int,default=18647);a=p.parse_args();run(a.cache,a.out,a.arm,a.port)
