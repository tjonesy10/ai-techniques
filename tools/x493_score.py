"""Fit held-out readout only after actual matched extraction, retain replayable Gram."""
import hashlib,json,sys,time,resource
from pathlib import Path
import numpy as np
from x493_prepare import prepare
from x492_representation import base,order,tokens
LAMBDAS=(.001,.01,.1,1,10)
def indices(entries,split,kind='primary'):
    return np.array([i for i,e in enumerate(entries) if e['split']==split and e['kind']==kind],dtype=int)
def group_pairs(entries,split,kind='primary'):
    groups={}
    for i,e in enumerate(entries):
        if e['split']==split and e['kind']==kind:
            g=groups.setdefault(e['group'],{});assert e['label'] not in g;g[e['label']]=i
    assert all(set(g)=={0,1} for g in groups.values())
    return [(g[0],g[1]) for g in groups.values()]
def performances(scores,entries,split,kind='primary'):
    ids=indices(entries,split,kind); pairs=group_pairs(entries,split,kind)
    truth=np.array([e['label'] for e in entries]);pred=scores>=0
    return {'n':len(ids),'groups':len(pairs),'correct':int(np.sum(pred[ids]==truth[ids])),'strict_rank':sum(bool(scores[p]>scores[n]) for n,p in pairs),'both_correct':sum(bool(not pred[n] and pred[p]) for n,p in pairs),'ties':sum(bool(scores[p]==scores[n]) for n,p in pairs)}
def fit(k,entries):
    tr=indices(entries,'train');y=np.array([2*entries[i]['label']-1 for i in tr],dtype=np.float64)
    kt=k[np.ix_(tr,tr)]; all_tr=k[:,tr]; c=kt.mean(axis=0);grand=kt.mean()
    centered=kt-kt.mean(axis=1)[:,None]-c[None,:]+grand
    cross=all_tr-all_tr.mean(axis=1)[:,None]-c[None,:]+grand
    scores=[];metrics=[]
    for l in LAMBDAS:
        a=np.linalg.solve(centered+l*np.eye(len(tr)),y-y.mean());s=cross@a+y.mean()
        scores.append(s);metrics.append(performances(s,entries,'validation'))
    choice=max(range(len(LAMBDAS)),key=lambda i:(metrics[i]['strict_rank'],metrics[i]['correct'],-i))
    return scores[choice],LAMBDAS[choice],metrics
def normalized(v):
    norms=np.linalg.norm(v,axis=1)
    if np.any(norms==0) or not np.isfinite(norms).all():raise ValueError('zero/nonfinite row norm')
    return v/norms[:,None]
def parse(path,entries):
    rows=[]
    for i,l in enumerate(path.read_text().splitlines()):
        p=l.split('\t')
        if i>=len(entries) or p[0]!=entries[i]['id'] or len(p)!=3078 or p[1]!='ok' or int(p[3])!=3072:raise ValueError('row format/identity '+str(i))
        vec=np.array(p[6:],dtype='<f4')
        if not np.isfinite(vec).all() or not 0<int(p[2])<=1024 or not all(np.isfinite(float(x)) and float(x)>=0 for x in p[4:6]):raise ValueError('invalid')
        rows.append((vec,{'id':p[0],'tokens':int(p[2]),'cpu_s':float(p[4]),'wall_s':float(p[5]),'vector_sha256':hashlib.sha256(vec.tobytes()).hexdigest()}))
    if len(rows)!=len(entries):raise ValueError('incomplete')
    return np.stack([r[0] for r in rows]),[r[1] for r in rows]
def main():
    src,out,tmp=map(Path,sys.argv[1:4]);begin=time.process_time()
    entries,_,rows,counts=prepare(src);manifest=json.loads((out/'manifest.json').read_text())
    assert manifest=={'entries':entries,'eligible_groups':counts}
    timing={str(d):json.loads((out/f'depth{d}.timing.json').read_text()) for d in (1,2)}
    if not all(t['exit_code']==0 and t['output_lines']==len(entries) for t in timing.values()):
        (out/'summary.json').write_text(json.dumps({'complete':False,'timing':timing},indent=2)+'\n');return
    grams={};vectors={};raw_meta={};costs={}
    for d in (1,2):
        v,m=parse(tmp/f'depth{d}.tsv',entries);vectors[str(d)]=v;raw_meta[str(d)]=m;u=normalized(v.astype(np.float64));grams[str(d)]=u@u.T
    feats=[];lex_cpu=[]
    for e in entries:
        t=time.process_time();row=rows[e['id']];a,b=tokens(row['sentence1']),tokens(row['sentence2']);vb,_,_=base(a,b);o=order(a,b);feats.append(vb+o);lex_cpu.append(time.process_time()-t)
    f=np.array(feats);tr=indices(entries,'train');center=f[tr].mean(axis=0);std=f[tr].std(axis=0);std[std<1e-12]=1
    lex=normalized((f-center)/std);grams['lex']=lex@lex.T
    results={};scores={};test=indices(entries,'test')
    for name in ('lex','1','2'):
        t=time.process_time();s,lam,val=fit(grams[name],entries);fit_cpu=time.process_time()-t
        scores[name]=s;results[name]={'lambda':lam,'validation_candidates':val,'test':performances(s,entries,'test'),'fit_cpu_s':fit_cpu}
    prior=json.loads((Path(__file__).resolve().parents[1]/'runs/X492-heldout-001/summary.json').read_text())
    t=time.process_time();s=f@np.array(prior['weights']['joint']);prior_cpu=time.process_time()-t;scores['prior']=s
    results['prior']={'test':performances(s,entries,'test'),'readout_cpu_s':prior_cpu}
    score0=np.zeros(len(entries));scores['inventory']=score0;results['inventory']={'test':performances(score0,entries,'test')}
    lookup={e['id']:i for i,e in enumerate(entries)}
    checks={}
    for name in ('1','2'):
        s=scores[name];rev=indices(entries,'test','reverse');rep=indices(entries,'test','repeat')
        match=sum(bool((s[i]>=0)==(s[lookup[entries[i]['original']]]>=0)) for i in rev)
        rank_match=sum(bool((s[p]>s[n])==(s[lookup[entries[p]['original']]]>s[lookup[entries[n]['original']]])) for n,p in group_pairs(entries,'test','reverse'))
        repeat_diff=max(float(np.max(np.abs(vectors[name][i].astype(float)-vectors[name][lookup[entries[i]['original']]].astype(float)))) for i in rep)
        repeat_pred=sum(bool((s[i]>=0)==(s[lookup[entries[i]['original']]]>=0)) for i in rep)
        checks[name]={'reverse_prediction_match':match,'reverse_rank_match':rank_match,'repeat_max_abs':repeat_diff,'repeat_prediction_match':repeat_pred}
        costs[name]={'test_feature_cpu_s':sum(raw_meta[name][i]['cpu_s'] for i in test),'total_child_cpu_s':timing[name]['cpu_s']}
    lex_sum=sum(lex_cpu[i] for i in test)
    for name in ('lex','prior'):costs[name]={'test_feature_cpu_s':lex_sum,'total_feature_cpu_s':sum(lex_cpu)}
    for name in costs:
        correct=results[name]['test']['correct'];costs[name]['test_cpu_per_correct']=costs[name]['test_feature_cpu_s']/max(1,correct)
    rec=[]
    for i,e in enumerate(entries):
        rec.append({'id':e['id'],'group':e['group'],'kind':e['kind'],'label':e['label'],'scores':{k:float(v[i]) for k,v in scores.items()},'embedding':{d:raw_meta[d][i] for d in ('1','2')},'lexical_features':feats[i]})
    np.savez_compressed(out/'gram.npz',**grams)
    (out/'receipts.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rec))
    summary={'complete':True,'results':results,'checks':checks,'costs':costs,'timing':timing,'eligible_groups':counts,'score_cpu_s':time.process_time()-begin,'peak_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n')
if __name__=='__main__':main()
