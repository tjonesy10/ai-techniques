"""Actual Dory conditional reference qualification on pinned GAP validation."""
import collections
import datetime as dt
import hashlib
import json
import os
import resource
import subprocess
import sys
import time
from pathlib import Path

from tools import x549_reference_binding as base

PIN = '2d784f66b390404f554704b9aef6dcde8845e79dda9886b8391cf7e9a24fdb98'
MODEL_SHA = 'ba476fb88f856d329ce98786e26b6574b2c556864f9651132d46a0589b74272c'
GRAMMAR = 'root ::= "{\\"reference\\":" ("\\"A\\"" | "\\"B\\"" | "\\"neither\\"" | "\\"hold\\"") "}"\n'
CHOICES = ('A','B','neither','hold')


def digest(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        while b:=f.read(1024*1024):
            h.update(b)
    return h.hexdigest()


def select(root):
    for k,h in base.PINS.items():
        assert digest(root/f'gap-{k}.tsv')==h
    assert digest(root/'gap-validation.tsv')==PIN
    fit,_=base.read(root/'gap-development.tsv')
    previous,_=base.read(root/'gap-test.tsv')
    test,excluded=base.read(root/'gap-validation.tsv')
    urls={r['url'] for r in fit+previous}
    texts={base.norm(r['text']) for r in fit+previous}
    seen=set();out=[]
    for r in sorted(test,key=lambda r:base.sha('X550:'+r['id'])):
        if r['url'] in urls or base.norm(r['text']) in texts or r['url'] in seen:
            continue
        spans=sorted([(p,p+len(n)) for p,n in (*r['candidates'],(r['p'],r['pron']))])
        if any(a[1]>b[0] for a,b in zip(spans,spans[1:])):
            continue
        seen.add(r['url'])
        out.append(r)
        if len(out)==24:break
    assert len(out)==24 and len(seen)==24
    assert not any(r['url'] in urls or base.norm(r['text']) in texts for r in out)
    return out,fit


def prompt(r,swap):
    cs=r['candidates'][::-1] if swap else r['candidates']
    marked=[(c[0],c[1],mark) for c,mark in zip(cs,'AB')]+[(r['p'],r['pron'],'P')]
    text=r['text']
    for pos,n,tag in sorted(marked,reverse=True):
        assert text[pos:pos+len(n)]==n
        text=text[:pos]+f'[{tag}]'+n+f'[/{tag}]'+text[pos+len(n):]
    return ('Resolve the marked target pronoun [P]. Return A or B if exactly one marked candidate refers to the same person; return neither if neither does; return hold if uncertain or both. Use only the passage. Return JSON.\nPassage: '+text+'\nJSON: '),cs


def inputs(rows):
    return [(r['id']+'-'+str(s),r,s,*prompt(r,s)) for r in rows for s in (0,1)]


def prepare(root,directory):
    rows,_=select(root)
    ix=inputs(rows)
    directory.mkdir(exist_ok=True,parents=True)
    (directory/'inputs.tsv').write_text(''.join(f'{i}\t{p.encode().hex()}\t{GRAMMAR.encode().hex()}\n' for i,r,s,p,cs in ix))
    print('Prepared',len(ix),'prompts, no labels in input')


def execute(directory,model,probe,depth):
    assert depth in (1,2) and digest(model)==MODEL_SHA
    dest=directory/f'dory-{depth}.tsv'
    started=dt.datetime.now(dt.timezone.utc).isoformat()
    before=resource.getrusage(resource.RUSAGE_CHILDREN); t=time.monotonic()
    env={'PATH':'/usr/bin:/bin:/usr/local/bin','HOME':'/tmp/dory-isolated/home','TMPDIR':'/tmp/dory-isolated/tmp','LANG':'C.UTF-8'}
    with (directory/'inputs.tsv').open('rb') as src,dest.open('wb') as out,(directory/f'dory-{depth}.log').open('wb') as err:
        try:
            rc=subprocess.run([str(probe),str(model),str(depth)],stdin=src,stdout=out,stderr=err,env=env,timeout=600).returncode
        except subprocess.TimeoutExpired:
            rc=124
    end=resource.getrusage(resource.RUSAGE_CHILDREN)
    info=dict(depth=depth,started_at=started,completed_at=dt.datetime.now(dt.timezone.utc).isoformat(),exit_code=rc,cpu_s=end.ru_utime+end.ru_stime-before.ru_utime-before.ru_stime,
              wall_s=time.monotonic()-t,peak_rss_kib=end.ru_maxrss,raw_sha256=digest(dest),
              model_sha256=MODEL_SHA,probe_sha256=digest(probe))
    (directory/f'process-{depth}.json').write_text(json.dumps(info,indent=2)+'\n')
    print(info)


def parse(text,stop):
    if stop!='brace':return None
    try:
        d=json.loads(text)
        if type(d) is dict and set(d)=={'reference'} and d['reference'] in CHOICES:
            return d['reference']
    except (ValueError,TypeError):pass
    return None


def mapped(label,cs):
    if label in ('A','B'):return cs[ord(label)-65][0]
    return label


def correct(choice,gold):
    return (type(choice) is int and gold=={choice}) or (choice=='neither' and not gold)


def collect(directory,depth,ix):
    expected={i for i,*_ in ix}; raw={};load=None
    p=directory/f'dory-{depth}.tsv'
    for line in p.read_text().splitlines():
        f=line.split('\t')
        if f[0]=='LOAD':
            assert load is None and len(f)==3
            load=list(map(float,f[1:]));continue
        assert len(f)==7 and f[0] in expected and f[0] not in raw
        i,t,encoded,n,stop,cpu,wall=f
        text=bytes.fromhex(encoded).decode('utf-8',errors='replace')
        raw[i]=dict(raw=text,choice=parse(text,stop),prompt_tokens=int(t),generated_tokens=int(n),stop=stop,cpu_s=float(cpu),wall_s=float(wall))
    result=json.loads((directory/f'process-{depth}.json').read_text())
    assert result['raw_sha256']==digest(p)
    result['load']=load
    return raw,result


def metrics(ix,preds):
    c=collections.Counter();groups=collections.defaultdict(list)
    for i,r,s,p,cs in ix:
        label=preds[i]; val=mapped(label,cs)
        good=correct(val,r['gold'])
        # Verify label mapping independently from canonical candidate order.
        target=r['candidates'][(0 if label=='A' else 1)^s][0] if label in ('A','B') else label
        assert val==target and good==((target=='neither' and not r['gold']) or (len(r['gold'])==1 and target in r['gold']))
        c['views']+=1
        c[f'correct_{s}']+=good
        c['hold']+=label=='hold';c['missing']+=label is None
        c['wrong']+=not good and label not in ('hold',None)
        groups[r['id']].append((val,good,label))
    for group in groups.values():
        assert len(group)==2
        a,b=group
        c['both_correct']+=a[1] and b[1]
        c['stable_coordinate']+=type(a[0]) is int and a[0]==b[0]
        c['stable_wrong']+=type(a[0]) is int and a[0]==b[0] and not a[1]
        c['same_label']+=a[2] in ('A','B') and a[2]==b[2]
        c['both_neither']+=a[2]==b[2]=='neither'
    assert c['views']==c['correct_0']+c['correct_1']+c['hold']+c['missing']+c['wrong']
    return dict(c)


def baselines(ix,fit,rows):
    from sklearn.feature_extraction import FeatureHasher
    from sklearn.linear_model import LogisticRegression
    hasher=FeatureHasher(n_features=4096,input_type='dict',alternate_sign=False)
    y=[int(c[0] in r['gold']) for r in fit for c in r['candidates']]
    out={}
    for arm in base.ARMS:
        t=time.process_time();fit_cpu=0.
        if arm in ('nearest','preceding'):
            positions={r['id']:base.heuristic(r,arm) for r in rows}
            guards={r['id']:None for r in rows}
        else:
            m=LogisticRegression(C=1,solver='liblinear',max_iter=500,random_state=549).fit(base.matrix(fit,hasher,arm=='lexical'),y)
            fit_cpu=time.process_time()-t;t=time.process_time()
            scores=m.predict_proba(base.matrix(rows,hasher,arm=='lexical'))[:,1].reshape(-1,2)
            positions={r['id']:base.choose(r['candidates'],s) for r,s in zip(rows,scores)}
            guards={r['id']:base.guarded(r['candidates'],s) for r,s in zip(rows,scores)}
        ps={i:('A' if positions[r['id']]==cs[0][0] else 'B') for i,r,s,p,cs in ix}
        cost=time.process_time()-t
        out[arm]=metrics(ix,ps)|dict(inference_cpu=cost,fit_cpu=fit_cpu,guard_correct=sum(r['gold']=={guards[r['id']]} for r in rows),guard_wrong=sum(guards[r['id']] is not None and r['gold']!={guards[r['id']]} for r in rows),guard_hold=sum(guards[r['id']] is None for r in rows))
    return out


def score(root,directory,out,runtime):
    rows,fit=select(root);ix=inputs(rows)
    records=[];results=baselines(ix,fit,rows);proc={}
    for depth in (1,2):
        raw,result=collect(directory,depth,ix);proc[str(depth)]=result
        ps={}
        for i,r,s,p,cs in ix:
            rec=raw.get(i,dict(choice=None,stop='missing'))
            ps[i]=rec['choice']
            records.append(dict(id=i,depth=depth,prompt_sha256=base.sha(p),source_sha256=base.sha(r['text']),
                          positions=[c[0] for c in cs],gold=sorted(r['gold']),
                          proposal=mapped(rec['choice'],cs),**rec))
        results[str(depth)]=metrics(ix,ps)|dict(actual=len(raw),tokens=sum(v['prompt_tokens'] for v in raw.values()),generated=sum(v['generated_tokens'] for v in raw.values()))
    one,two=results['1'],results['2']
    gates=[True,len(rows)==24,len({r['url'] for r in rows})==24 and runtime['verified'],
           all(results[str(d)]['actual']==48 and not results[str(d)]['missing'] and all(r.get('prompt_tokens',0)+96<=1024 for r in records if r['depth']==d) for d in (1,2)),
           len(records)==96,all(proc[str(d)]['wall_s']<=600.1 and proc[str(d)]['exit_code']==0 for d in (1,2))]
    competent=lambda m:m['correct_0']>=18 and m['correct_1']>=18 and m['both_correct']>=17
    best=max(base.ARMS,key=lambda a:results[a]['both_correct'])
    per=lambda d:proc[str(d)]['cpu_s']/max(1,results[str(d)]['both_correct'])
    bcost=(results[best]['inference_cpu']+results[best]['fit_cpu'])/max(1,results[best]['both_correct'])
    adoption=[competent(one),competent(two),two['both_correct']>=one['both_correct']+3,two['stable_wrong']<=one['stable_wrong'],per(2)<=1.25*per(1) and per(2)<=1.25*bcost]
    report=dict(results=results,process=proc,runtime=runtime,gates=gates,adoption_gates=adoption,adoption=all(gates+adoption),best_baseline=best,source_pins=base.PINS|{'validation':PIN},gold_cardinality=dict(collections.Counter(len(r['gold']) for r in rows)))
    out.mkdir(exist_ok=True,parents=True)
    (out/'result.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    (out/'receipts.jsonl').write_text(''.join(json.dumps(r,sort_keys=True)+'\n' for r in records))
    print(json.dumps(report))


if __name__=='__main__':
    action=sys.argv[1]
    if action=='prepare':prepare(Path(sys.argv[2]),Path(sys.argv[3]))
    elif action=='run':execute(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]),int(sys.argv[5]))
    elif action=='score':score(Path(sys.argv[2]),Path(sys.argv[3]),Path(sys.argv[4]),json.loads(Path(sys.argv[5]).read_text()))
