"""Independent source-based slot evaluation and validation calibration replay."""
import pathlib,sys,json,collections,math,random,statistics,copy,gzip
from tools.x152_audit import load as split_map

def read(p):
    return json.loads(gzip.open(p,'rt').read() if p.suffix=='.gz' else p.read_text())
def source(root):
    splits=split_map(root)
    public={}
    for line in (root/'pub.jsonl').open():
        p=json.loads(line);i=p['item_id']
        if i not in splits['val'] and i not in splits['test']:continue
        public[i]={t['name']:set(t.get('parameters',{}).get('required',[])) for t in p['tools']}
    labels={}
    for line in (root/'oracle.jsonl').open():
        o=json.loads(line);i=o['item_id']
        if i not in public:continue
        t=o['twin_worlds'][0]['gold_calls'][0]['name'];site=o['positions']['k']['fill_sites'][0]
        assert site['tool']==t and t in public[i]
        s=site['arg'] if o['cell'] in ('AI','CI') else None
        labels[i]=(t,s)
    return splits,public,labels

def check(rows,expected,public):
    assert len(rows)==len(expected) and {r['id'] for r in rows}==set(expected)
    for r in rows:
        assert set(r['tools'])==set(public[r['id']])
        for t,v in r['tools'].items():
            assert set(v['slots'])==public[r['id']][t]
            assert all(math.isfinite(x) and 0<=x<=1 for x in [v['p'],v['lexical'],*v['slots'].values()])
def decide(r,mode,threshold,gold):
    if mode=='gold':rank=[gold]
    else:
        field='lexical' if mode=='lexical' else 'p'
        rank=[k for _,k in sorted((-v[field],k) for k,v in r['tools'].items())]
    t=rank[0]
    slotrank=sorted((-p,s) for s,p in r['tools'][t]['slots'].items())
    s=slotrank[0][1] if slotrank and -slotrank[0][0]>=threshold else None
    return {'tool':t,'top3':rank[:3],'slot':s}
def rates(dec,labels):
    a=[(v,labels[i]) for i,v in dec.items() if labels[i][1] is not None]
    b=[(v,labels[i]) for i,v in dec.items() if labels[i][1] is None]
    ask=statistics.mean(v['slot'] is not None for v,_ in a)
    act=statistics.mean(v['slot'] is None for v,_ in b)
    ask_exact=statistics.mean((v['tool'],v['slot'])==y for v,y in a)
    act_exact=statistics.mean((v['tool'],v['slot'])==y for v,y in b)
    n=len(dec)
    return dict(ask_recall=ask,act_recall=act,accuracy=(ask*len(a)+act*len(b))/n,ask_exact=ask_exact,act_exact=act_exact,
       full_exact=(ask_exact*len(a)+act_exact*len(b))/n,tool_top1=statistics.mean(v['tool']==labels[i][0] for i,v in dec.items()),tool_top3=statistics.mean(labels[i][0] in v['top3'] for i,v in dec.items()))
def threshold(rows,labels,mode):
    opts=[]
    for j in range(1,20):
        t=j/20
        d={r['id']:decide(r,mode,t,labels[r['id']][0]) for r in rows}
        a=rates(d,labels);ar,ac,ex=a['ask_recall'],a['act_recall'],a['ask_exact']
        opts.append(((ar>=.9,ac if ar>=.9 else ar,ex if ar>=.9 else ac,ar if ar>=.9 else ex,-t),t))
    return max(opts)[1]
def evaluate(res,src,base):
    splits,public,labels=src
    check(res['validation'],splits['val'],public);check(res['test'],splits['test'],public)
    out={}
    test=splits['test']
    for m in ('lexical','learned','gold','learned_fixed'):
        mode='learned' if m=='learned_fixed' else m
        t=.5 if m=='learned_fixed' else threshold(res['validation'],labels,mode)
        if m!='learned_fixed':assert abs(res['thresholds'][m]-t)<1e-12
        pred={r['id']:decide(r,mode,t,labels[r['id']][0]) for r in res['test']}
        assert pred==res['predictions'][m]
        score=rates(pred,labels)
        cell=collections.defaultdict(list)
        for i,v in pred.items():cell[test[i][2]].append(v['slot'] is None)
        ar={c:statistics.mean(v) for c,v in cell.items()}
        score['cell_act_rates']=ar
        score['completeness']=(ar['CC']+ar['AC']-ar['CI']-ar['AI'])/2
        score['ambiguity']=(ar['AC']+ar['AI']-ar['CC']-ar['CI'])/2
        out[m]=score
    # X152 validation chooses comparator before test outcomes.
    base_val={}
    for m,arm in base['arms'].items():
        base_val[m]=statistics.mean((r['p']>=arm['threshold'])==(labels[r['id']][1] is not None) for r in arm['validation'])
    winner=max(sorted(base_val),key=base_val.get)
    base_scores={m:statistics.mean((r['calibrated']=='ASK')==(labels[r['id']][1] is not None) for r in a['test']) for m,a in base['arms'].items()}
    baseline={r['id']:r['calibrated']=='ASK' for r in base['arms'][winner]['test']}
    groups=collections.defaultdict(list)
    for i,v in res['predictions']['learned'].items():
        true=labels[i][1] is not None
        groups[test[i][1]].append(int((v['slot'] is not None)==true)-int(baseline[i]==true))
    cluster=list(groups.values());rng=random.Random(42);draws=[]
    for _ in range(2000):
        sample=rng.choices(cluster,k=len(cluster));draws.append(sum(map(sum,sample))/sum(map(len,sample)))
    draws.sort();ci=[draws[50],draws[1949]]
    a=out['learned']
    gate=dict(ask=a['ask_recall']>=.9,act=a['act_recall']>=.8,top1=a['tool_top1']>=.8,ask_exact=a['ask_exact']>=.8,act_exact=a['act_exact']>=.8,gain=a['accuracy']>=max(base_scores.values())+.05,ci=ci[0]>0)
    unsupported=sum(labels[i][1] is not None and labels[i][1] not in public[i][labels[i][0]] for i in test)
    return dict(metrics=out,validation_baseline=winner,baseline_val_accuracy=base_val,baseline_test_accuracy=base_scores,paired_ci=ci,gate=gate,passed=all(gate.values()),unsupported_required_slot_cases=unsupported,validation_records=len(splits['val']),test_records=len(test))
def main():
    root=pathlib.Path(sys.argv[1]);src=source(root)
    a,b=[read(pathlib.Path(p)) for p in sys.argv[2:4]]
    base=read(pathlib.Path('runs/X152-heldout-001/receipts.json'))
    r=evaluate(a,src,base);rr=evaluate(b,src,base)
    assert r==rr
    assert all(a[k]==b[k] for k in ['validation','test','thresholds','predictions'])
    rejected=0
    for k in ('duplicate','tool','slot','threshold','label','prob','prediction'):
        bad=copy.deepcopy(a); row=bad['test'][0]; tool=next(iter(row['tools']))
        if k=='duplicate':bad['test'][0]=bad['test'][1]
        elif k=='tool':row['tools']['not a tool']=row['tools'].pop(tool)
        elif k=='slot':row['tools'][tool]['slots']['not a slot']=.9
        elif k=='threshold':bad['thresholds']['learned']=.123
        elif k=='label':bad['predictions']['learned'][row['id']]['slot']='bad'
        elif k=='prob':row['tools'][tool]['p']=-1
        elif k=='prediction':bad['predictions']['learned'][row['id']]['tool']='bad'
        try:evaluate(bad,src,base)
        except AssertionError:rejected+=1
    assert rejected==7
    r.update(repeat_exact=True,corruptions_rejected=rejected)
    pathlib.Path(sys.argv[4]).write_text(json.dumps(r,indent=2)+'\n');print(json.dumps(r,indent=2))
if __name__=='__main__':main()
