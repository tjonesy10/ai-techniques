"""Predict next *recorded event categories*, never execute or publish trace payloads."""
from __future__ import annotations
import argparse,collections,gzip,hashlib,json,resource,time
from pathlib import Path

COHORTS={230:'train',232:'train',234:'heldout',236:'transfer'}
START=('@START','');END=('@END','');CAP=16*1024*1024
ARMS=('marginal','persistence','fsm','variable')

def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def digest(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def rawhash(x):return hashlib.sha256(x).hexdigest()
def source_manifest():
    rows=[];manifests={}
    for x,split in COHORTS.items():
        p=Path(f'runs/X{x}-heldout-001/source-manifest.json');b=p.read_bytes();m=json.loads(b);manifests[str(x)]=rawhash(b)
        for f in m['files']:rows.append(dict(cohort=x,split=split,task=f.get('task',m.get('task')),bytes=f.get('bytes',f.get('size')),**{k:f[k] for k in ('name','path','sha256')}))
    assert len(rows)==52 and len({f['name'] for f in rows})==52
    tasks={s:{f['task'] for f in rows if f['split']==s} for s in ('train','heldout','transfer')}
    assert not (tasks['train']&tasks['heldout'] or tasks['train']&tasks['transfer'] or tasks['heldout']&tasks['transfer'])
    return dict(source_manifests=manifests,files=rows,tasks={s:len(v) for s,v in tasks.items()})
def read_timeline(root,f):
    path=root/f['name'];b=path.read_bytes();assert len(b)==f['bytes'] and rawhash(b)==f['sha256']
    with gzip.open(path,'rb') as z:raw=z.read(CAP+1)
    assert len(raw)<=CAP;data=json.loads(raw);assert data['task']==f['task'];seq=[];begun=False
    end=len(data['events'])
    for i,e in enumerate(data['events']):
        k=e.get('k')
        if not begun:
            if k!='prompt' or not e.get('first'):continue
            begun=True
        if k=='grade':end=i;break
        kind=k if isinstance(k,str) and k else '<unknown>'
        tool=e.get('tool');tool=tool if isinstance(tool,str) and tool else ''
        assert kind not in ('@START','@END')
        seq.append((i,(kind,tool)))
    assert begun and seq;seq.append((end,END));return digest(data['run']),seq

def transitions(seq):
    before=START;prev=START
    for pos,target in seq:
        yield pos,before,prev,target
        before,prev=prev,target

def best(counts):return min(counts,key=lambda label:(-counts[label],label))
def train(seqs):
    marginal=collections.Counter();single=collections.defaultdict(collections.Counter);pair=collections.defaultdict(collections.Counter)
    for seq in seqs:
        for _,before,prev,target in transitions(seq):
            marginal[target]+=1;single[prev][target]+=1;pair[before,prev][target]+=1
    return marginal,single,pair

def predict(m,prev2,prev):
    marginal,single,pair=m;g=best(marginal);f=best(single[prev]) if prev in single else g;p=pair.get((prev2,prev));v=best(p) if p and sum(p.values())>=5 else f
    return dict(marginal=g,persistence=prev,fsm=f,variable=v)

def summary(rows):
    groups=collections.defaultdict(list)
    for r in rows:groups[r['trace']].append(r)
    acc={a:sum(r['correct'][a] for r in rows)/len(rows) for a in ARMS}
    per={k:dict(n=len(v),correct={a:sum(r['correct'][a] for r in v) for a in ARMS}) for k,v in sorted(groups.items())}
    return dict(n=len(rows),runs=len(groups),accuracy=acc,macro={a:sum(v['correct'][a]/v['n'] for v in per.values())/len(per) for a in ARMS},per_trace=per,unseen=sum(r['unseen_target'] for r in rows),rare=sum(r['rare_target'] for r in rows),unknown_state=sum(r['unseen_previous'] for r in rows))

def run(root,out):
    begin=time.process_time();m=source_manifest();sources={s:[] for s in ('train','heldout','transfer')};seen=set()
    for f in m['files']:
        trace,seq=read_timeline(root,f);assert trace not in seen;seen.add(trace);sources[f['split']].append((trace,seq))
    reading=time.process_time()-begin;t=time.process_time();model=train(seq for _,seq in sources['train']);training=time.process_time()-t
    marginal,single,pair=model
    # Numeric state footprint is digest-only serialized counts, not runtime heap size.
    model_wire=dict(marginal=sorted((digest(k),v) for k,v in marginal.items()),single={digest(k):sorted((digest(y),v) for y,v in c.items()) for k,c in single.items()},pair={digest(k):sorted((digest(y),v) for y,v in c.items()) for k,c in pair.items()})
    rows=[];t=time.process_time()
    for split in ('heldout','transfer'):
        for trace,seq in sources[split]:
            for pos,p2,p1,y in transitions(seq):
                z=predict(model,p2,p1);rows.append(dict(split=split,trace=trace,ordinal=pos,prefix=digest((p2,p1)),target=digest(y),predictions={a:digest(v) for a,v in z.items()},correct={a:v==y for a,v in z.items()},unseen_target=y not in marginal,rare_target=marginal[y]<5,unseen_previous=p1 not in single))
    scoring=time.process_time()-t
    result={s:summary([r for r in rows if r['split']==s]) for s in ('heldout','transfer')}
    a,b=result['heldout']['accuracy'],result['transfer']['accuracy'];gates=dict(fsm_held=a['fsm']-a['marginal']>=.05,fsm_transfer=b['fsm']>=b['marginal'],variable_held=a['variable']-a['fsm']>=.02,variable_transfer=b['variable']>=b['fsm'])
    result.update(gates=gates,counts=dict(train_traces=len(sources['train']),train_targets=sum(marginal.values()),labels=len(marginal),fsm_states=len(single),pair_states=len(pair),wire_bytes=len(canonical(model_wire).encode()),model_sha256=digest(model_wire)),cpu=dict(source_read=reading,fit=training,score=scoring,total_before_write=time.process_time()-begin),peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    out.mkdir(parents=True,exist_ok=False);(out/'source-manifest.json').write_text(json.dumps(m,indent=2,sort_keys=True)+'\n');(out/'receipts.jsonl').write_text(''.join(canonical(r)+'\n' for r in rows));(out/'model-counts.json').write_text(canonical(model_wire)+'\n');(out/'report.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();r=run(a.source,a.output);print(json.dumps({s:{k:r[s][k] for k in ('n','runs','accuracy','macro')} for s in ('heldout','transfer')},indent=2))
