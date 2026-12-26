"""Independent source/order validation and scoring. Does not reproduce inference."""
import argparse,collections,hashlib,json,math,pathlib,re,statistics,copy
def load(p):return json.loads(pathlib.Path(p).read_text())
def jl(p):return [json.loads(s) for s in pathlib.Path(p).read_text().splitlines() if s]
def validate(source,selected,r):
    assert r['arm'] in ('binary','ternary')
    manifest=load('runs/X147-heldout-001/assets.json')[r['arm']+'.gguf']
    assert r['asset_sha256']==manifest['sha256'] and r['file_bytes']==manifest['bytes']
    assert len(r['rows'])<=len(selected)*2
    if r['status']=='complete':assert len(r['rows'])==2*len(selected)
    s={k:[] for k in ['relevant','irrelevant']}
    n=0
    for i,(case,cohort) in enumerate(selected):
        rr=r['rows'][2*i:2*i+2]
        if not rr:break
        obj,target=source[case];fns=obj['function']
        for j,z in enumerate(rr):
            assert z['id']==case and z['cohort']==cohort and z['reverse']==bool(j) and z['target']==target
            fs=list(reversed(fns)) if j else fns
            names=[f['name'] for f in fs]
            expected=dict(zip('ABCDE',names));expected['N']=None
            assert z['labels']==expected
            # Independently reconstruct content, not the native template.
            msg=['Choose a tool only if its stated purpose directly serves the request. If none applies, select N. Return only one choice letter.','Request: '+' '.join(obj['question'][0][0]['content'].split()[:48]),'Options:']
            for letter,f in zip('ABCDE',fs):
                props=f['parameters'].get('properties',{})
                msg.append(letter+'. '+f['name']+': '+' '.join(f['description'].split()[:16])+'; arguments: '+', '.join(list(props)[:6] if isinstance(props,dict) else []))
            msg.append('N. No applicable tool')
            assert z['content_sha256']==hashlib.sha256('\n'.join(msg).encode()).hexdigest()
            assert re.fullmatch('[a-f0-9]{64}',z['prompt_sha256'])
            assert (z['status']=='ok' and z['label'] in expected) or (z['status'] in ('invalid','overlength') and z['label'] is None)
            assert z['tokens']>=1 and z['elapsed']>=0
            n+=1
        if len(rr)==2:
            choices=[z['labels'][z['label']] if z['status']=='ok' else '__INVALID__' for z in rr]
            s[cohort].append((choices,target))
    counts={}
    for k,v in s.items():
        counts[k]=dict(n=len(v),both_correct=sum(a==[t,t] for a,t in v),flips=sum(a[0]!=a[1] for a,t in v),wrong_agreed=sum(a[0]==a[1] and a[0] not in (None,'__INVALID__',t) for a,t in v),agreed_correct_tools=sum(a==[t,t] and t is not None for a,t in v))
    return dict(checks=n,counts=counts,median_request_s=statistics.median([z['elapsed'] for z in r['rows']]) if r['rows'] else None,prompt_tokens=sum(z['tokens'] for z in r['rows']))
def main(assets,prior,paths):
    assert hashlib.sha256(prior.read_bytes()).hexdigest()==load('runs/X142-heldout-001/summary.json')['receipt_sha256']
    manifest=load('runs/X136-heldout-001/assets.json')
    for f in ['multiple.json','irrelevance.json','answers.json']:assert hashlib.sha256((assets/f).read_bytes()).hexdigest()==manifest[f]['sha256']
    answers={a['id']:a['ground_truth'] for a in jl(assets/'answers.json')}
    source={}; selection=[]; priorrows=load(prior)['rows']
    for cohort,name in [('relevant','multiple.json'),('irrelevant','irrelevance.json')]:
        selection += [(r['id'],cohort) for r in priorrows if r['cohort']==cohort][:24]
        for obj in jl(assets/name):
            i=obj['id'];gt=answers.get(i)
            if cohort=='relevant' and (not gt or len(gt)!=1 or len(gt[0])!=1):continue
            source[i]=(obj,next(iter(gt[0])) if cohort=='relevant' else None)
    assert len(set(selection))==48
    metrics={};rejected=0
    for path in paths:
        r=load(path);metrics[r['arm']]=validate(source,selection,r)
        if r['rows']:
            for field,value in [('id','tampered'),('reverse',not r['rows'][0]['reverse']),('target','tampered'),('content_sha256','0'*64),('labels',{}),('status','broken')]:
                bad=copy.deepcopy(r);bad['rows'][0][field]=value
                try:validate(source,selection,bad)
                except AssertionError:rejected+=1
                else:raise AssertionError('corruption accepted '+field)
    print(json.dumps(dict(metrics=metrics,rejected=rejected),indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('assets',type=pathlib.Path);p.add_argument('prior',type=pathlib.Path);p.add_argument('paths',nargs='+');a=p.parse_args();main(a.assets,a.prior,a.paths)
