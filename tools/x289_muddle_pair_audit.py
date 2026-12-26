"""Independently reconstruct IDs, source splits, decisions and calibration."""
import argparse
from collections import defaultdict
import hashlib,json,math
from pathlib import Path

NAMES=('style_ordinary','target_ordinary','target_paired','dialogue_ordinary','dialogue_paired')
SPLITS=('sgd_val','sgd_test','hammerbench_test')

def read(source,name,sha):
    b=(source/name).read_bytes();assert hashlib.sha256(b).hexdigest()==sha
    return json.loads(b) if name=='splits.json' else [json.loads(x) for x in b.splitlines()]

def reference(source):
    p=read(source,'items_public.jsonl','f222065fb492d5f0a2b44e3e50d5f1850723b8fc172e46ffd93ab656d06f0372')
    o=read(source,'oracle_private.jsonl','0f97c0e404b90ddeec21e714e51c5a0d47576d08228e2d7b24b60fdd1700ff82')
    s=read(source,'splits.json','2159aee7b1d5e40fd1d8b1860003a31c63765525894c4d1a4b6e68c455a35e05')
    pub={r['item_id']:r for r in p};assert len(pub)==len(p)==len(o)==4352
    assert {r['item_id'] for r in o}==set(pub)
    split={}
    for k in ('train','val','test'):
        for q in s[k]:assert q not in split;split[q]=k
    assert set(s['heldout'])==set(s['val'])|set(s['test'])
    groups=defaultdict(set);counts=defaultdict(int);ref={}
    for r in o:
        i=r['item_id'];q=r['quad_id'];c=r['cell'];u=pub[i];label={'CC':1,'AC':1,'CI':0,'AI':0}[c]
        assert r['expected_decision']['decision']==('ACT' if label else 'ASK')
        assert r['prefix_sha256']==u['prefix_sha256'] and r['shared_context_sha256']==u['shared_context_sha256']
        src=u['benchmark']['name'];part=src+'_'+split[q];groups[q].add((c,part));counts[part]+=1
        if part in SPLITS:ref[i]=(q,c,label,part)
    assert len(groups)==1088 and all(len(g)==4 and len({part for c,part in g})==1 for g in groups.values())
    assert [counts[k] for k in ('sgd_train',*SPLITS)]==[2088,336,628,228]
    return ref

def verify(row,expected,threshold):
    assert (row['quad'],row['cell'],row['label'],row['split'])==expected
    s=row['score'];assert math.isfinite(s) and 0<=s<=1
    assert row['fixed']==int(s>=.5) and row['calibrated']==int(s>=threshold)

def score(rows,field):
    quads=defaultdict(list);cells={k:dict(correct=0,total=0) for k in ('CC','AC','CI','AI')}
    total=sum(r['label'] for r in rows);true_act=false_act=0
    for r in rows:
        correct=r[field]==r['label'];quads[r['quad']].append(correct)
        cells[r['cell']]['total']+=1;cells[r['cell']]['correct']+=correct
        true_act+=r[field]==1 and r['label']==1;false_act+=r[field]==1 and r['label']==0
    assert total*2==len(rows) and all(len(x)==4 for x in quads.values())
    return dict(quads=len(quads),whole_quads=sum(all(x) for x in quads.values()),true_act=true_act,false_act=false_act,false_ask=total-true_act,complete=total,incomplete=len(rows)-total,balanced_accuracy=(true_act+total-false_act)/len(rows),cells=cells)

def audit(source,out):
    expected=reference(source);allrows=[json.loads(x) for x in (out/'scores.jsonl').read_text().splitlines()]
    assert len(allrows)==5*len(expected)==5960
    m=json.loads((out/'metrics.json').read_text());assert set(m['arms'])==set(NAMES)
    scored={}
    for name in NAMES:
        rows=[r for r in allrows if r['policy']==name];keyed={r['item_id']:r for r in rows}
        assert len(rows)==len(keyed)==len(expected) and set(keyed)==set(expected)
        v=[r for r in rows if r['split']=='sgd_val'];n=sum(r['label']==0 for r in v)
        candidates=[]
        for j in range(102):
            t=j/100;bad=sum(r['label']==0 and r['score']>=t for r in v)
            if bad*10<=n:candidates.append((sum(r['label']==1 and r['score']>=t for r in v),t))
        threshold=max(candidates)[1];assert threshold==m['arms'][name]['threshold']
        for i,row in keyed.items():verify(row,expected[i],threshold)
        scored[name]={split:{field:score([r for r in rows if r['split']==split],field) for field in ('fixed','calibrated')} for split in SPLITS}
    a=scored['dialogue_ordinary'];b=scored['dialogue_paired']
    h=a['hammerbench_test']['calibrated'];t=b['hammerbench_test']['calibrated'];s=a['sgd_test']['calibrated'];u=b['sgd_test']['calibrated']
    def cpu(name):return sum(m['arms'][name]['splits'][split]['cpu_s'] for split in SPLITS[1:])
    gates=dict(hammer_quad_gain=(t['whole_quads']-h['whole_quads'])*10>=t['quads'],hammer_false_act=t['false_act']*20<=t['incomplete'],hammer_complete=t['true_act']*10>=7*t['complete'],sgd_no_regression=u['whole_quads']>=s['whole_quads'],cost=cpu('dialogue_paired')<=2*cpu('dialogue_ordinary'))
    r=allrows[0];threshold=m['arms'][r['policy']]['threshold'];controls=0
    for field,value in [('label',1-r['label']),('quad','wrong'),('score',float('nan')),('fixed',1-r['fixed']),('calibrated',1-r['calibrated'])]:
        try:verify(dict(r,**{field:value}),expected[r['item_id']],threshold)
        except AssertionError:controls+=1
        else:raise AssertionError(field)
    assert set(list(expected)[1:])!=set(expected)
    result=dict(expected_items=len(expected),decisions=len(allrows),scores=scored,resources=m,gates=gates,gate=all(gates.values()),controls=controls+1)
    (out/'audit.json').write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({'gates':gates,'scores':{a:{k:v['calibrated'] for k,v in s.items()} for a,s in scored.items()}},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args();audit(a.source,a.output)
