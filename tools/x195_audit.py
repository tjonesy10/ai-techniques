"""Independent connected grouping, scaler checks, manual logits and outcome audit."""
import argparse, collections, copy, gzip, hashlib, json, math, pathlib, resource, time
from .x194_audit import view_a, features, n, evidence, sha, logistic, gate
from .x194_audit import digest
ARMS=('axis','source_rich','target_axis','target_rich')
CAL=('source_rich','target_axis','target_rich')
ROOT=pathlib.Path(__file__).resolve().parents[1]

def components(qs,tables):
    adjacency=collections.defaultdict(set);families=collections.defaultdict(list)
    for q in qs:
        i=q['id'];keys=[('t',q['table_id']),('body',digest(tables[q['table_id']][0])),('q',n(q['question']))]
        if q['paraphrase_group']:keys.append(('para',q['paraphrase_group']))
        for k in keys:families[k].append(i)
    for ids in families.values():
        for i in ids:adjacency[i].update(ids)
    unseen={q['id'] for q in qs};groups={}
    while unseen:
        i=min(unseen);pending=[i];component=set()
        while pending:
            v=pending.pop()
            if v in component:continue
            component.add(v);pending.extend(adjacency[v]-component)
        unseen-=component;groups[i]=component
    return {i:dict(group=g,fold=f%5) for f,g in enumerate(sorted(groups,key=lambda x:hashlib.sha256(x.encode()).hexdigest())) for i in groups[g]}
def calibrate(rows,golds,arm):
    opts=[]
    for score in (.2,.4,.6,.8,.9):
        for margin in (0.,.05,.1,.2):
            chosen=[(golds[r['id']],gate(r,arm,(score,margin))) for r in rows];sel=[(g,tuple(c)) for g,c in chosen if c is not None];a=len(sel);c=sum(g==c for g,c in sel)
            if a>=10 and c/a>=.9:opts.append((c,a-c,score,margin,a))
    if not opts:return dict(gate=None,correct=0,accepted=0,qualified=0)
    c,w,p,m,a=min(opts,key=lambda x:(-x[0],*x[1:4]));return dict(gate=[p,m],correct=c,accepted=a,qualified=len(opts))
def check_row(r,records,pars,source):
    i=r['id'];keys,F,items,_=records[i];expected={'axis':[f[0]+f[1]+.25*f[2] for f in F],'source_rich':[logistic(f,source) for f in F],'target_axis':[logistic(f[:4],pars['target_axis']) for f in F],'target_rich':[logistic(f,pars['target_rich']) for f in F]}
    assert set(r['scores'])==set(r['ranks'])==set(expected)
    for arm,s in expected.items():
        got=r['scores'][arm];assert len(got)==len(s) and all(abs(x-y)<=1e-7 for x,y in zip(got,s))
        ranks=sorted([[list(c),v,len(evidence(items[c]).encode())] for c,v in zip(keys,got)],key=lambda r:(-r[1],r[0]))[:5];assert ranks==r['ranks'][arm]
def check_scaler(pars,features):
    N=len(features)
    for arm,k in [('target_axis',4),('target_rich',25)]:
        p=pars[arm]
        assert len(p['mean'])==len(p['scale'])==len(p['coef'])==k
        for j in range(k):
            m=math.fsum(f[j] for f in features)/N;v=math.fsum((f[j]-m)**2 for f in features)/N;scale=math.sqrt(v) if v>1e-24 else 1.
            assert abs(p['mean'][j]-m)<1e-9 and abs(p['scale'][j]-scale)<1e-8
def main():
    p=argparse.ArgumentParser();p.add_argument('ait',type=pathlib.Path);p.add_argument('source',type=pathlib.Path);p.add_argument('first',type=pathlib.Path);p.add_argument('repeat',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    raw=gzip.decompress((a.first/'receipts.json.gz').read_bytes());assert raw==gzip.decompress((a.repeat/'receipts.json.gz').read_bytes())
    ps=(a.first/'params.json').read_bytes();assert ps==(a.repeat/'params.json').read_bytes()
    times=[json.loads((d/'timing.json').read_text()) for d in (a.first,a.repeat)];assert all(t['receipt_sha256']==sha(raw) and t['model_parameter_sha256']==sha(ps) for t in times)
    rec=json.loads(raw);pars=json.loads(ps);pin=json.loads((ROOT/'runs/X195-heldout-001/source-manifest.json').read_text());sp=(a.source/'params.json').read_bytes();sr=gzip.decompress((a.source/'receipts.json.gz').read_bytes());assert sha(sp)==pin['source_parameter_sha256'] and sha(sr)==pin['source_receipt_sha256']
    source=json.loads(sp)['rich_lr'];source_rows=json.loads(sr);fixed=source_rows['calibration']['rich_lr']['gate']
    qs=lambda f:[json.loads(l) for l in f.read_text().splitlines()];questions=qs(a.ait/'raw_data/aitqa_questions.jsonl');tables={t['id']:view_a(t) for t in qs(a.ait/'raw_data/aitqa_tables.jsonl')}
    split=components(questions,tables);assert split==rec['split'];golds={};records={};truth={}
    for q in questions:
        i=q['id'];body,it=tables[q['table_id']];keys,F,_=features(q['question'],body,it);ans={n(v) for v in q['answers'] if n(v)}
        m=[c for c,v in it.items() if n(v[0]) in ans];golds[i]=m[0] if len(q['answers'])==1 and len(m)==1 else None;records[i]=(keys,F,it,ans)
    assert len(golds)==515 and sum(g is not None for g in golds.values())==440
    counts=collections.defaultdict(collections.Counter);sels=collections.defaultdict(collections.Counter);census=[];tested=[];checks=0;controls=0;foldmetrics=[]
    def verify_split(f,fold):
        assert fold['fold']==f
        train=[q['id'] for q in questions if split[q['id']]['fold'] not in (f,(f+1)%5) and golds[q['id']] is not None]
        dev=[q['id'] for q in questions if split[q['id']]['fold']==(f+1)%5];test=[q['id'] for q in questions if split[q['id']]['fold']==f]
        assert train==fold['train'] and dev==[r['id'] for r in fold['dev']] and test==[r['id'] for r in fold['test']]
        gs=lambda ids:{split[i]['group'] for i in ids}
        assert not(gs(train)&gs(dev) or gs(train)&gs(test) or gs(dev)&gs(test))
        return train,dev,test
    def verify_gate(row,cal):
        for arm in CAL:assert row['selected'][arm]==gate(row,arm,cal[arm]['gate'])
        assert row['selected']['source_fixed']==gate(row,'source_rich',fixed)
    for f,fold in enumerate(rec['folds']):
        tr,d,t=verify_split(f,fold);tested+=t
        F=[v for i in tr for v in records[i][1]];assert len(F)==fold['train_candidates'];check_scaler(pars[str(f)],F)
        census.append(dict(fold=f,train_unique=len(tr),train_candidates=len(F),dev=len(d),dev_unique=sum(golds[i] is not None for i in d),test=len(t),test_unique=sum(golds[i] is not None for i in t),test_groups=len({split[i]['group'] for i in t})))
        for r in fold['dev']+fold['test']:check_row(r,records,pars[str(f)],source)
        cal={arm:calibrate(fold['dev'],golds,arm) for arm in CAL};assert cal==fold['calibration']
        local=collections.defaultdict(collections.Counter);ls=collections.defaultdict(collections.Counter)
        for r in fold['test']:
            i=r['id'];keys,_,it,ans=records[i];g=golds[i];verify_gate(r,cal)
            for arm in ARMS:
                for k in (1,3,5):
                    ranks=r['ranks'][arm][:k];cs={tuple(v[0]) for v in ranks};b=sum(v[2] for v in ranks);ways=dict(n=1,eligible=int(g is not None),exact=int(g in cs),answer=int(bool(ans) and ans<={n(it[c][0]) for c in cs}),bytes=b)
                    counts[arm,k].update(ways);local[arm,k].update(ways);checks+=1
            for arm in (*CAL,'source_fixed'):
                c=r['selected'][arm];c=tuple(c) if c is not None else None
                z=dict(n=1,eligible=int(g is not None),accepted=int(c is not None),exact=int(c is not None and c==g),answer=int(c is not None and bool(ans) and ans<={n(it[c][0])}))
                sels[arm].update(z);ls[arm].update(z);checks+=1
            if not controls and len(keys)>2 and len(tr)>0:
                cases=[]
                bad=copy.deepcopy(fold);bad['train'].append(i);cases.append(lambda:verify_split(f,bad))
                for typ in ('score','coordinate','byte'):
                    b=copy.deepcopy(r)
                    if typ=='score':b['scores']['target_rich'][0]+=1
                    elif typ=='coordinate':b['ranks']['target_rich'][0][0]=[-1,-1]
                    else:b['ranks']['target_rich'][0][2]+=1
                    cases.append(lambda b=b:check_row(b,records,pars[str(f)],source))
                badp=copy.deepcopy(pars[str(f)]);badp['target_rich']['mean'][0]+=1;cases.append(lambda:check_scaler(badp,F))
                badg=copy.deepcopy(r);badg['selected']['target_rich']=[-1,-1];cases.append(lambda:verify_gate(badg,cal))
                for c in cases:
                    try:c()
                    except AssertionError:controls+=1
                    else:raise AssertionError('corruption accepted')
        foldmetrics.append(dict(fold=f,top1={a:dict(local[a,1]) for a in ARMS},selective={a:dict(v) for a,v in ls.items()},calibration=cal))
    assert len(tested)==len(set(tested))==515 and controls==6
    mets={a:{str(k):dict(counts[a,k]) for k in (1,3,5)} for a in ARMS};sel={a:{**v,'precision':v['exact']/v['accepted'] if v['accepted'] else None,'coverage':v['exact']/v['eligible']} for a,v in sels.items()}
    m=mets['target_rich']['1'];b=mets['source_rich']['1'];s=sel['target_rich']
    gates=dict(source_gain=(m['exact']-b['exact'])/440>=.05,axis_gain=(m['exact']-mets['axis']['1']['exact'])/440>=.05,bytes=m['bytes']<=1.1*b['bytes'],precision=(s['precision'] or 0)>=.9,coverage=s['coverage']>=.2,audit=True)
    out=dict(census=census,groups=len({v['group'] for v in split.values()}),metrics=mets,selective=sel,fold_metrics=foldmetrics,checks=checks,training_scalers=10,corruptions_rejected=controls,repeat_exact=True,receipt_sha256=sha(raw),model_parameter_sha256=sha(ps),audit_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,gates=gates,gate_pass=all(gates.values()))
    a.output.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n');print(census,{a:v['1'] for a,v in mets.items()},sel,gates)
if __name__=='__main__':main()
