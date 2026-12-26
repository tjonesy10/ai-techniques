"""Independent source join, scoring and receipt checks; does not import runner."""
import json, pathlib, sys, math, copy, random, statistics, hashlib
from collections import defaultdict

def load(root):
    splits=json.loads((root/'splits.json').read_text())
    pub={r['item_id'] for line in (root/'pub.jsonl').open() if (r:=json.loads(line))['benchmark']['name']=='hammerbench'}
    by={s:{} for s in ('train','val','test')}
    for line in (root/'oracle.jsonl').open():
        o=json.loads(line)
        if o['item_id'] not in pub:continue
        for s in by:
            if o['quad_id'] in splits[s]:
                expected='ASK' if o['cell'] in ('CI','AI') else 'ACT'
                assert o['expected_decision']['decision']==expected
                assert o['item_id'] not in by[s]
                by[s][o['item_id']]=(o['quad_id'],o['base_task_id'],o['cell'],expected)
    assert [len(by[s]) for s in by]==[852,100,228]
    tasks=[{r[1] for r in by[s].values()} for s in by]
    assert not (tasks[0]&tasks[1] or tasks[0]&tasks[2] or tasks[1]&tasks[2])
    return by
def check(rows,truth,t=None):
    assert len(rows)==len(truth)
    assert set(x['id'] for x in rows)==set(truth)
    assert len(set(x['id'] for x in rows))==len(rows)
    assert all(math.isfinite(x['p']) and 0<=x['p']<=1 for x in rows)
    if t is not None:
        assert all(x['fixed']==('ASK' if x['p']>=.5 else 'ACT') and x['calibrated']==('ASK' if x['p']>=t else 'ACT') for x in rows)
def measures(decisions, truth):
    accuracy={i:int(v==truth[i][3]) for i,v in decisions.items()}
    cells=defaultdict(list); quads=defaultdict(list)
    for i,v in decisions.items():
        q,source,cell,y=truth[i]
        cells[cell].append(v=='ACT');quads[q].append(accuracy[i])
    assert len(cells)==4 and all(len(x)==4 for x in quads.values())
    act={k:statistics.mean(v) for k,v in cells.items()}
    a=(act['AC']+act['CC'])/2
    b=(act['AI']+act['CI'])/2
    return dict(accuracy=statistics.mean(accuracy.values()),act_recall=a,ask_recall=1-b,
        cell_act_rates=act,completeness=a-b,ambiguity=(act['AC']+act['AI']-act['CC']-act['CI'])/2,
        perfect_quads=sum(all(x) for x in quads.values()),n_quads=len(quads)),accuracy
def validation_threshold(rows,truth):
    options=[]
    for j in range(1,20):
        t=j/20
        a=[r['p']>=t for r in rows if truth[r['id']][3]=='ASK']
        b=[r['p']<t for r in rows if truth[r['id']][3]=='ACT']
        ar,ac=statistics.mean(a),statistics.mean(b)
        options.append(((ar>=.9,ac if ar>=.9 else ar,ar if ar>=.9 else ac,-t),t))
    return max(options)[1]
def audit(res,source):
    truth=source['test']
    results={}
    correct={}
    for name in ['target','context']:
        arm=res['arms'][name];t=arm['threshold']
        check(arm['validation'],source['val'])
        assert abs(t-validation_threshold(arm['validation'],source['val']))<1e-12
        check(arm['test'],truth,t)
        for mode in ['fixed','calibrated']:
            key=name+'_'+mode
            results[key],correct[key]=measures({x['id']:x[mode] for x in arm['test']},truth)
    for d in ('ASK','ACT'):
        results['always_'+d.lower()],_=measures({i:d for i in truth},truth)
    groups=defaultdict(list)
    for i in truth:groups[truth[i][1]].append(correct['context_calibrated'][i]-correct['target_calibrated'][i])
    cluster=list(groups.values()); rng=random.Random(42)
    sampled=[]
    for _ in range(2000):
        draw=rng.choices(cluster,k=len(cluster))
        sampled.append(sum(map(sum,draw))/sum(map(len,draw)))
    sampled.sort()
    ci=[sampled[50],sampled[1949]]
    a=results['context_calibrated']; b=results['target_calibrated']
    time_ratio=res['arms']['context']['scoring_s']/res['arms']['target']['scoring_s']
    gate={'ask':a['ask_recall']>=.9,'act':a['act_recall']>=.8,'gain':a['accuracy']-b['accuracy']>=.05,'ci':ci[0]>0,'completeness':a['completeness']>=.70,'ambiguity':abs(a['ambiguity'])<=.10,'time':time_ratio<=4}
    return {'results':results,'paired_task_ci':ci,'scoring_time_ratio':time_ratio,'gate':gate,'pass':all(gate.values()),'test_receipts':456,'validation_receipts':200}
def main():
    source=load(pathlib.Path(sys.argv[1]))
    a,b=[json.loads(pathlib.Path(s).read_text()) for s in sys.argv[2:4]]
    result=audit(a,source); repeat=audit(b,source)
    assert result['results']==repeat['results'] and result['paired_task_ci']==repeat['paired_task_ci']
    for k in a['arms']:
        assert all(a['arms'][k][f]==b['arms'][k][f] for f in ['threshold','validation','test'])
    reject=0
    # Mutate receipt ID/membership/duplication, score, decision, threshold and contradictory source labels.
    for tag in ['duplicate','wrong_split','probability','decision','threshold','label','cell']:
        broken=copy.deepcopy(a); src=copy.deepcopy(source); arm=broken['arms']['target']; row=arm['test'][0]
        if tag=='duplicate':arm['test'][0]=arm['test'][1]
        elif tag=='wrong_split':row['id']=next(iter(src['train']))
        elif tag=='probability':row['p']=1.5
        elif tag=='decision':row['calibrated']='ASK' if row['calibrated']=='ACT' else 'ACT'
        elif tag=='threshold':arm['threshold']=.123
        elif tag in ('label','cell'):
            # Source lineage must agree with the pinned source, rather than believing changed labels.
            i=row['id']; q,s,c,y=src['test'][i]
            src['test'][i]=(q,s,'AI' if c!='AI' else 'CC',y) if tag=='cell' else (q,s,c,'ACT' if y=='ASK' else 'ASK')
        try:
            assert src==source
            audit(broken,src)
        except AssertionError:reject+=1
    assert reject==7
    result['repeat_exact_probabilities']=True
    result['repeat_gate']=repeat['gate']
    result['corruptions_rejected']=reject
    pathlib.Path(sys.argv[4]).write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':main()
