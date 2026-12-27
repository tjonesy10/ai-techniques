"""Independent replay against pinned source and separate count construction."""
from __future__ import annotations
import argparse,collections,gzip,hashlib,json
from pathlib import Path

def j(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False)
def h(x):return hashlib.sha256(j(x).encode()).hexdigest()
def bsha(b):return hashlib.sha256(b).hexdigest()
def audit(root,out):
    manifest=json.loads((out/'source-manifest.json').read_text());records=[]
    splits={230:'train',232:'train',234:'heldout',236:'transfer'};expected=[]
    for cohort,split in splits.items():
        raw=Path(f'runs/X{cohort}-heldout-001/source-manifest.json').read_bytes();assert bsha(raw)==manifest['source_manifests'][str(cohort)]
        m=json.loads(raw)
        for f in m['files']:
            task,size=(m['task'],f['size']) if cohort==236 else (f['task'],f['bytes'])
            expected.append(dict(cohort=cohort,split=split,task=task,bytes=size,**{k:f[k] for k in ('name','path','sha256')}))
    assert expected==manifest['files'] and len(expected)==52
    for f in expected:
        data=(root/f['name']).read_bytes();assert bsha(data)==f['sha256'] and len(data)==f['bytes']
        with gzip.open(root/f['name'],'rb') as stream: decoded=stream.read(16*1024*1024+1)
        assert len(decoded)<=16*1024*1024
        p=json.loads(decoded);assert p['task']==f['task'];events=p['events'];run=h(p['run'])
        start=next(i for i,e in enumerate(events) if e.get('k')=='prompt' and e.get('first'));end=next((i for i,e in enumerate(events) if i>=start and e.get('k')=='grade'),len(events));tags=[]
        for e in events[start:end]:
            kind=e.get('k');tool=e.get('tool');tags.append((kind if type(kind)==str and kind else '<unknown>',tool if type(tool)==str and tool else ''))
        tags.append(('@END',''));pad=[('@START','')]*2+tags
        records.extend((f['split'],run,i,b,a,y) for i,b,a,y in zip(range(start,end+1),pad,pad[1:],pad[2:]))
    fit=[r for r in records if r[0]=='train'];test=[r for r in records if r[0]!='train']
    all_y=collections.Counter(t[-1] for t in fit);single=collections.Counter((a,y) for _,_,_,b,a,y in fit);pair=collections.Counter((b,a,y) for _,_,_,b,a,y in fit)
    def mode(count):return sorted(count.items(),key=lambda kv:(-kv[1],kv[0]))[0][0]
    marginal=mode(all_y);states={};pairs={}
    for (a,y),n in single.items():states.setdefault(a,{})[y]=n
    for (b,a,y),n in pair.items():pairs.setdefault((b,a),{})[y]=n
    wire=dict(marginal=sorted((h(k),v) for k,v in all_y.items()),single={h(k):sorted((h(y),v) for y,v in c.items()) for k,c in states.items()},pair={h(k):sorted((h(y),v) for y,v in c.items()) for k,c in pairs.items()});assert json.loads(j(wire))==json.loads((out/'model-counts.json').read_text())
    receipts=[json.loads(x) for x in (out/'receipts.jsonl').read_text().splitlines()];assert len(receipts)==len(test);corruptions=0
    for (split,trace,i,b,a,y),row in zip(test,receipts):
        state=states.get(a);fsm=mode(state) if state else marginal;p=pairs.get((b,a),{});var=mode(p) if sum(p.values())>=5 else fsm;guesses=dict(marginal=marginal,persistence=a,fsm=fsm,variable=var)
        want=dict(split=split,trace=trace,ordinal=i,prefix=h((b,a)),target=h(y),predictions={k:h(v) for k,v in guesses.items()},correct={k:v==y for k,v in guesses.items()},unseen_target=y not in all_y,rare_target=all_y[y]<5,unseen_previous=a not in states)
        assert row==want
        if corruptions<8:
            broken=dict(row,ordinal=i+1) if corruptions%2 else dict(row,predictions=dict(row['predictions'],fsm='0'*64))
            try:assert broken==want
            except AssertionError:corruptions+=1
            else:raise AssertionError('corrupt receipt')
    report=json.loads((out/'report.json').read_text());assert report['counts']['model_sha256']==h(wire) and report['counts']['wire_bytes']==len(j(wire).encode())
    assert report['counts']['train_targets']==len(fit) and report['counts']['labels']==len(all_y) and report['counts']['fsm_states']==len(states) and report['counts']['pair_states']==len(pairs)
    for split in ('heldout','transfer'):
        rows=[r for r in receipts if r['split']==split];r=report[split];assert r['n']==len(rows)
        grouped=collections.defaultdict(list)
        for z in rows:grouped[z['trace']].append(z)
        assert len(grouped)==r['runs'];assert r['unseen']==sum(z['unseen_target'] for z in rows) and r['rare']==sum(z['rare_target'] for z in rows) and r['unknown_state']==sum(z['unseen_previous'] for z in rows)
        for a in ('marginal','persistence','fsm','variable'):
            assert r['accuracy'][a]==sum(z['correct'][a] for z in rows)/len(rows)
            macro=[]
            for k,v in grouped.items():
                correct=sum(z['correct'][a] for z in v);assert r['per_trace'][k]['n']==len(v) and r['per_trace'][k]['correct'][a]==correct;macro.append(correct/len(v))
            assert abs(r['macro'][a]-sum(macro)/len(macro))<1e-12
    assert corruptions==8;result=dict(traces=len({r[1] for r in records}),train_transitions=len(fit),audited_transitions=len(test),audited_predictions=4*len(test),corruptions_rejected=corruptions)
    (out/'audit.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n');return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();print(json.dumps(audit(a.source,a.output)))
