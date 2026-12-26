"""Pinned native Bonsai comparison, tool name selection only."""
import argparse,hashlib,json,os,pathlib,re,subprocess,time,urllib.request,urllib.error,collections,math
from tools.prepare_model_runtime import verify
ROOT=pathlib.Path('runs/X147-heldout-001')
def read(p):return json.loads(p.read_text())
def sha(s):return hashlib.sha256(s).hexdigest()
def lines(p):return [json.loads(l) for l in p.read_text().splitlines() if l]
def cases(assets,receipt):
    assert sha(receipt.read_bytes())==read(pathlib.Path('runs/X142-heldout-001/summary.json'))['receipt_sha256']
    manifest=read(pathlib.Path('runs/X136-heldout-001/assets.json'))
    for n in ('multiple.json','irrelevance.json','answers.json'):
        assert sha((assets/n).read_bytes())==manifest[n]['sha256']
    ans={a['id']:a['ground_truth'] for a in lines(assets/'answers.json')}
    cases=[]
    for kind,f in [('relevant','multiple.json'),('irrelevant','irrelevance.json')]:
        wanted=[r['id'] for r in read(receipt)['rows'] if r['cohort']==kind][:24];assert len(wanted)==24
        ix={r['id']:r for r in lines(assets/f)}
        for i in wanted:
            r=ix[i]; fs=r['function']; target=next(iter(ans[i][0])) if kind=='relevant' else None
            cases.append(dict(id=i,cohort=kind,text=r['question'][0][0]['content'],functions=fs,target=target))
    return cases
def prompt(c,reverse):
    fs=c['functions'][::-1] if reverse else c['functions']; opts=[]
    for i,f in enumerate(fs):
        prop=f['parameters'].get('properties',{})
        opts.append(f'{chr(65+i)}. {f["name"]}: '+ ' '.join(f['description'].split()[:16])+'; arguments: '+', '.join(list(prop)[:6] if isinstance(prop,dict) else []))
    content='Choose a tool only if its stated purpose directly serves the request. If none applies, select N. Return only one choice letter.\nRequest: '+' '.join(c['text'].split()[:48])+'\nOptions:\n'+'\n'.join(opts+['N. No applicable tool'])
    return content,{chr(65+i):f['name'] for i,f in enumerate(fs)}|{'N':None}
def request(port,path,payload=None,timeout=20):
    url=f'http://127.0.0.1:{port}{path}'
    data=json.dumps(payload).encode() if payload is not None else None
    req=urllib.request.Request(url,data=data,headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=timeout) as f:return json.load(f)
def rss(pid):
    m=re.search(r'^VmHWM:\s+(\d+)',pathlib.Path(f'/proc/{pid}/status').read_text(),re.M)
    return int(m.group(1)) if m else 0
def main(cache,assets,receipt,out,arm,port,selected_cases=None):
    target=cache/(arm+'.gguf'); meta=read(ROOT/'assets.json')[target.name]
    assert verify(target,meta['bytes'],meta['sha256'])
    runtime=cache/'llama-b13708'
    out.mkdir(parents=True,exist_ok=False)
    started=time.monotonic(); rows=[];high=0;status='complete';error=None;startup=None
    with (out/'server.log').open('w') as log:
        p=subprocess.Popen([str(runtime/'llama-server'),'-m',str(target),'-ngl','0','-t','4','-c','2048','-np','1','--host','127.0.0.1','--port',str(port),'--no-warmup'],stdout=log,stderr=log,env=os.environ|{'LD_LIBRARY_PATH':str(runtime)})
        try:
            while True:
                if p.poll() is not None:raise RuntimeError('server exited before readiness')
                if time.monotonic()-started>60:raise TimeoutError('startup timeout')
                high=max(high,rss(p.pid))
                try:
                    if request(port,'/health',timeout=1).get('status')=='ok':break
                except (OSError,urllib.error.HTTPError):pass
                time.sleep(.2)
            startup=time.monotonic()-started
            for c in (cases(assets,receipt) if selected_cases is None else selected_cases):
                for rev in (False,True):
                    if time.monotonic()-started>220:raise TimeoutError('model run budget')
                    content,mapping=prompt(c,rev)
                    templ=request(port,'/apply-template',{'messages':[{'role':'user','content':content}],'add_generation_prompt':True})
                    assert isinstance(templ.get('prompt'),str) and templ['prompt']!=content,'native template unavailable'
                    full=templ['prompt']+'Choice:'
                    n=len(request(port,'/tokenize',{'content':full,'add_special':True})['tokens'])
                    t=time.monotonic()
                    if n>2046: output=''; state='overlength'; info={}
                    else:
                        res=request(port,'/completion',{'prompt':full,'n_predict':2,'temperature':0,'grammar':'root ::= ['+''.join(mapping)+']','cache_prompt':False,'seed':42},timeout=20)
                        output=res['content'].strip();state='ok' if output in mapping else 'invalid';info=res.get('timings',{})
                    rows.append(dict(id=c['id'],cohort=c['cohort'],reverse=rev,labels=mapping,target=c['target'],label=output if output in mapping else None,status=state,content_sha256=sha(content.encode()),prompt_sha256=sha(full.encode()),tokens=n,elapsed=time.monotonic()-t,timings=info))
                    high=max(high,rss(p.pid))
                    if high>3.5*1024**2:raise MemoryError('server RSS exceeds budget')
                if len(rows)%16==0: print(arm,len(rows),round(time.monotonic()-started,2),flush=True)
        except Exception as ex:
            status='failed';error=f'{type(ex).__name__}: {ex}'
        finally:
            p.terminate()
            try:p.wait(5)
            except subprocess.TimeoutExpired:p.kill();p.wait()
    result=dict(arm=arm,status=status,error=error,rows=rows,startup_s=startup,elapsed_s=time.monotonic()-started,peak_server_kib=high,file_bytes=target.stat().st_size,asset_sha256=meta['sha256'])
    (out/'receipt.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
    print({k:v for k,v in result.items() if k!='rows'},flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('cache','assets','receipt','out'):p.add_argument(k,type=pathlib.Path)
    p.add_argument('arm',choices=['binary','ternary']);p.add_argument('--port',type=int,default=18647)
    a=p.parse_args(); main(a.cache,a.assets,a.receipt,a.out,a.arm,a.port)
