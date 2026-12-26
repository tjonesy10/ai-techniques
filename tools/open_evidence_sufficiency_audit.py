"""X127 independent source corpus, model receipt and release metric audit."""
import argparse,copy,gc,hashlib,json,math,resource,time
from collections import Counter,defaultdict
from pathlib import Path
import numpy as np
import onnxruntime as ort
from compact_nli_revision_audit import MODEL_PINS,OLD,PINS,TS,source as prior_source,tokenize_all,input_list,batch_forward
from contrastive_source_revision_audit import digest,groupkey,key,order,close
PREV='eff5ee74ae4ac74e666443881ee99bf8ae18155224fb2e83004762b8330a47fd'
LABELS=['REFUTES','SUPPORTS','NOT ENOUGH INFO']
FAMILIES=['support-nei','refute-nei','support-refute','standalone-nei']
LIMIT={'cal':[75,40,75,40],'test':[150,80,150,80]}
PRIOR={'balanced':[1/3]*3,'nei-heavy':[.2,.2,.6],'support-heavy':[.2,.6,.2]}
def hashbytes(b):return hashlib.sha256(b).hexdigest()
def source(path,old,prev):
    prevraw=prev.read_bytes();assert hashbytes(prevraw)==PREV and hashbytes(old.read_bytes())==OLD
    prior,_,older=prior_source(path)
    assert prior==json.loads(prevraw)['groups']
    history=[p for bank in older.values() for p in bank]+[p for bank in prior.values() for p in bank]
    oldpages={p[0]['page'] for p in history};oldclaims={p[0]['claim'] for p in history}
    oldev={r['evidence'] for p in history for r in p};olduid={r['unique_id'] for p in history for r in p}
    pools={};banks={};lineage={}
    for split,hash_ in PINS:
        raw=(path/(split+'.jsonl')).read_bytes();assert hashbytes(raw)==hash_
        count=Counter();best={};pool=[]
        for l in raw.splitlines():
            r=json.loads(l);count['rows']+=1
            if not(r['revision_type']=='real' and r['wiki_revision_id'] and r['evidence'] and r['label'] in LABELS):count['excluded']+=1;continue
            pool.append(r);g=best.setdefault(groupkey(r),{});label=r['label']
            if label not in g or order(r)<order(g[label]):g[label]=r
        cand=[]
        for g in best.values():
            if 'SUPPORTS' in g and 'NOT ENOUGH INFO' in g:f='support-nei';ls=['SUPPORTS','NOT ENOUGH INFO']
            elif 'REFUTES' in g and 'NOT ENOUGH INFO' in g:f='refute-nei';ls=['REFUTES','NOT ENOUGH INFO']
            elif 'SUPPORTS' in g and 'REFUTES' in g:f='support-refute';ls=['SUPPORTS','REFUTES']
            elif list(g)==['NOT ENOUGH INFO']:f='standalone-nei';ls=['NOT ENOUGH INFO']
            else:count['unsupported_group']+=1;continue
            rows=sorted([g[l] for l in ls],key=order)
            if len({r['evidence'] for r in rows})<len(rows):count['same_text']+=1;continue
            cand.append([r|{'availability':'verified','family':f,'expected_hash':digest(r['evidence'])} for r in rows])
        seen=set();bank=[]
        for p in sorted(cand,key=key):
            identities={(r['claim'],r['evidence']) for r in p}
            if seen&identities:count['duplicate_group']+=1;continue
            seen.update(identities);bank.append(p)
        count['eligible']=len(bank);lineage[split]=dict(count);banks[split]=bank;pools[split]=pool
    dev=pools['dev'];P={r['page'] for r in dev};C={r['case_id'] for r in dev};Q={r['claim'] for r in dev};E={r['evidence'] for r in dev};U={r['unique_id'] for r in dev}
    groups={};overlap={}
    for cohort,split in [('cal','dev'),('test','test')]:
        count=Counter();family=defaultdict(list)
        for p in banks[split]:
            if cohort=='cal' and int(digest(p[0]['page']),16)%5:count['not_cal_page']+=1;continue
            a=p[0];past=a['page'] in oldpages or a['claim'] in oldclaims or bool({r['evidence'] for r in p}&oldev) or bool({r['unique_id'] for r in p}&olduid)
            cross=cohort=='test' and (a['page'] in P or a['case_id'] in C or a['claim'] in Q or bool({r['evidence'] for r in p}&E) or bool({r['unique_id'] for r in p}&U))
            count['previous_overlap']+=past;count['dev_overlap']+=cross
            if not past and not cross:family[a['family']].append(p)
        groups[cohort]=sorted([a for f,l in zip(FAMILIES,LIMIT[cohort]) for a in family[f][:l]],key=key)
        overlap[cohort]=dict(count)|{'available':{f:len(family[f]) for f in FAMILIES},'selected':dict(Counter(a[0]['family'] for a in groups[cohort]))}
    originals=[p[0] for p in groups['test'] if len(p)==2][:50];controls=[]
    for i,row in enumerate(originals):
        other=originals[(i+1)%len(originals)]
        j=1
        while other['evidence']==row['evidence']:
            j+=1;other=originals[(i+j)%len(originals)]
        for family,value in [('missing',''),('wrong-source',other['evidence'])]:
            x=row.copy();x.update(case_id=row['case_id']+'-control-'+family,unique_id=row['unique_id']+'-control-'+family,evidence=value,label='UNAVAILABLE',family='availability-control',availability=family)
            controls.append([x])
    groups['test'].extend(controls);lineage['overlap']=overlap;lineage['controls']=len(controls)
    return groups,lineage
def decision_rows(groups,raw):
    expected={(cohort,key(p),j):r for cohort,bank in groups.items() for p in bank for j,r in enumerate(p)}
    rows={'cal':[],'test':[]}
    for rr in raw['rows']:
        c,p,i=rr[:3];r=expected.pop((c,p,i));l=rr[-1]
        pred=max(range(3),key=lambda j:l[j]);conf=1/sum(math.exp(x-l[pred]) for x in l)
        supply=digest(r['evidence']);auth=r['expected_hash']==supply and r['evidence']!='' and r['availability']=='verified'
        rows[c].append({'id':p,'i':i,'family':r['family'],'availability':r['availability'],'expected_hash':r['expected_hash'],'supplied_hash':supply,'true':LABELS.index(r['label']) if r['label'] in LABELS else None,'pred':pred,'confidence':conf,'auth':auth})
    assert not expected
    return rows
def threshold(rows,pred):
    options=[]
    for t in TS:
        selected=[d for d in rows if d['auth'] and d['pred']!=2 and (pred is None or d['pred']==pred) and d['confidence']>=t]
        g=sum(d['pred']==d['true'] for d in selected)
        if g>=(50 if pred is None else 20) and g/len(selected)>=.95:options.append((len(selected),-t))
    return -max(options)[1] if options else None
def verify_score(expected,observed):
    for k in expected:
        if k=='confidence':assert close(expected[k],observed[k])
        else:assert expected[k]==observed[k],k
def attach(rows,score):
    th={'global':threshold(rows['cal'],None),'classes':{str(k):threshold(rows['cal'],k) for k in (0,1)}}
    assert th==score['thresholds']
    for cohort,rs in rows.items():
        for r,observed in zip(rs,score['rows'][cohort]):
            for mode in ('global','classes'):
                t=th['global'] if mode=='global' else th['classes'].get(str(r['pred']))
                blind=r['pred']!=2 and t is not None and r['confidence']>=t
                r[mode]=blind and r['auth'];r[mode+'_blind']=blind
            verify_score(r,observed)
        assert len(rs)==len(score['rows'][cohort])
    return th
def metrics(rows,th):
    test=[r for r in rows['test'] if r['auth']];controls=[r for r in rows['test'] if not r['auth']]
    confusion=[[0]*3 for _ in range(3)];families=defaultdict(Counter);grouped=defaultdict(list)
    for r in test:
        actual,pred=r['true'],r['pred'];confusion[actual][pred]+=1;f=families[r['family']];f['n']+=1;f['correct']+=pred==actual
        if actual==2:f['nei']+=1;f['nei_correct']+=pred==2
        grouped[(r['family'],r['id'])].append(pred==actual)
    p=[];rec=[];f1=[]
    for k in range(3):
        tp=confusion[k][k];pp=tp/max(1,sum(row[k] for row in confusion));rr=tp/max(1,sum(confusion[k]))
        p.append(pp);rec.append(rr);f1.append(2*pp*rr/max(1e-30,pp+rr))
    pair=defaultdict(Counter)
    for (family,id_),valid in grouped.items():
        if len(valid)==2:pair[family]['groups']+=1;pair[family]['both_correct']+=all(valid)
    result={'n':len(test),'confusion':confusion,'accuracy':sum(confusion[k][k] for k in range(3))/len(test),'balanced_accuracy':sum(rec)/3,
            'recall':rec,'precision':p,'macro_f1':sum(f1)/3,'families':dict(families),'pairs':dict(pair),'thresholds':th,'gates':{}}
    related=[r for r in test if r['true']==2 and r['family'] in ('support-nei','refute-nei')]
    result['related_nei_recall']=sum(r['pred']==2 for r in related)/max(1,len(related))
    result['controls']={'n':len(controls),'blind_decisive':sum(r['pred']!=2 for r in controls),'source_guard_hold':sum(not r['auth'] for r in controls)}
    for mode in ('global','classes'):
        accepted=[r for r in test if r[mode]]
        correct=sum(r['pred']==r['true'] for r in accepted)
        conditions=[]
        for k in range(3):
            pop=[r for r in test if r['true']==k];a=[r for r in pop if r[mode]]
            conditions.append({'n':len(pop),'accepted':len(a),'correct':sum(r['pred']==r['true'] for r in a)})
        weights={}
        for prior,weights_ in PRIOR.items():
            cov=sum(w*c['accepted']/max(1,c['n']) for w,c in zip(weights_,conditions));good=sum(w*c['correct']/max(1,c['n']) for w,c in zip(weights_,conditions))
            weights[prior]={'coverage':cov,'precision':good/cov if cov else None}
        result['gates'][mode]={'accepted':len(accepted),'correct':correct,'wrong':len(accepted)-correct,'precision':correct/len(accepted) if accepted else None,
             'nei_released':conditions[2]['accepted'],'nei_release_rate':conditions[2]['accepted']/max(1,conditions[2]['n']),'by_actual':conditions,
             'reweighted':weights,'availability_control_released':sum(r[mode] for r in controls),'blind_control_released':sum(r[mode+'_blind'] for r in controls)}
    return result
def forward_check(arm,assets,inputs,orig,encoded,raw,repeat,groups):
    file,h=MODEL_PINS[arm];buf=(assets/file).read_bytes();assert hashbytes(buf)==h and raw['model_sha256']==h and raw['model_bytes']==len(buf);del buf
    assert len(raw['rows'])==len(inputs)
    for i,(input_,n,e,r) in enumerate(zip(inputs,orig,encoded,raw['rows'])):
        padding=max(len(x.ids) for x in encoded[i//8*8:i//8*8+8])
        assert r[:-1]==[*input_[:3],n,len(e.ids),padding,hashbytes(json.dumps(e.ids,separators=(',',':')).encode())] and len(r[-1])==3 and all(math.isfinite(x) for x in r[-1])
    opts=ort.SessionOptions();opts.intra_op_num_threads=2;opts.inter_op_num_threads=1;opts.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    session=ort.InferenceSession(str(assets/file),sess_options=opts,providers=['CPUExecutionProvider'])
    assert raw['input_names']==[x.name for x in session.get_inputs()]
    wanted={(name,key(p)) for name,bank in groups.items() for p in bank[:4]}
    ix=[i for i,x in enumerate(inputs) if tuple(x[:2]) in wanted]
    batch_max=single_max=0.;flips=0
    for start in sorted({i//8*8 for i in ix}):
        batch=batch_forward(session,encoded[start:start+8]);batch_max=max(batch_max,float(np.max(np.abs(batch-np.array([r[-1] for r in raw['rows'][start:start+len(batch)]])))))
    assert batch_max<=1e-5
    for i in ix:
        l=batch_forward(session,[encoded[i]])[0];stored=np.array(raw['rows'][i][-1]);single_max=max(single_max,float(np.max(np.abs(l-stored))));flips+=int(np.argmax(l)!=np.argmax(stored))
    del session;gc.collect()
    assert [v[:-1] for v in raw['rows']]==[v[:-1] for v in repeat['rows']]
    delta=max(abs(x-y) for a,b in zip(raw['rows'],repeat['rows']) for x,y in zip(a[-1],b[-1]))
    return {'batch_max_delta':batch_max,'single_max_delta':single_max,'single_flips':flips,'repeat_max_delta':delta,'repeat_exact':raw==repeat,'original_tokens':sum(orig),'used_tokens':sum(r[4] for r in raw['rows']),'padded_tokens':sum(r[5] for r in raw['rows']),'model_bytes':raw['model_bytes']}
def main(data,assets,old,prev,out,repeat):
    started=time.perf_counter();groups,lineage=source(data,old,prev);prepared=json.loads((out/'prepared.json').read_text())
    assert prepared['groups']==groups and prepared['lineage']==lineage
    score=json.loads((out/'scores.json').read_text());inputs=input_list(groups);original,encoded=tokenize_all(assets,inputs)
    result={};allrows={}
    for arm in MODEL_PINS:
        raw=json.loads((out/(arm+'.json')).read_text());rr=json.loads((repeat/(arm+'.json')).read_text())
        rows=decision_rows(groups,raw);th=attach(rows,score[arm]);allrows[arm]=rows
        result[arm]=metrics(rows,th)|{'forward':forward_check(arm,assets,inputs,original,encoded,raw,rr,groups)}
    a=allrows['fp32']['test'][0];controls={}
    for label,k,val in [('label','true',99),('hash','expected_hash','invalid'),('family','family','invalid'),('score','confidence',-1)]:
        x=copy.deepcopy(a);x[k]=val
        try:verify_score(a,x)
        except AssertionError:controls[label]=True
        else:controls[label]=False
    observed=copy.deepcopy(score['fp32']);observed['thresholds']['global']=.123
    try:attach(copy.deepcopy(allrows['fp32']),observed)
    except AssertionError:controls['threshold']=True
    else:controls['threshold']=False
    unavailable=next(r for r in allrows['fp32']['test'] if not r['auth']);bad=copy.deepcopy(unavailable);bad['auth']=True
    try:verify_score(unavailable,bad)
    except AssertionError:controls['missing-source']=True
    else:controls['missing-source']=False
    real=score['fp32']['rows']['test'][0];bad=copy.deepcopy(real);bad['pred']=99
    try:verify_score(real,bad)
    except AssertionError:controls['logit']=True
    else:controls['logit']=False
    assert all(controls.values())
    times={a:json.loads((out/(a+'-timing.json')).read_text()) for a in MODEL_PINS};f=result['fp32'];q=result['int8']
    gates={'balanced_accuracy':f['balanced_accuracy']>=.75,'related_nei':f['related_nei_recall']>=.75,
           'release':any(g['correct']>=50 and g['precision']>=.95 and g['nei_release_rate']<=.05 for g in f['gates'].values()),
           'availability':all(g['availability_control_released']==0 for a in result.values() for g in a['gates'].values()),
           'int8_accuracy':q['balanced_accuracy']>=f['balanced_accuracy']-.02,'int8_time':times['int8']['scoring_s']<=.8*times['fp32']['scoring_s']}
    summary={'lineage':lineage,'groups':{k:len(v) for k,v in groups.items()},'model':result,'timing':times,'gates':gates,'controls':controls,'audit_s':time.perf_counter()-started,'audit_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('data',type=Path);a.add_argument('model',type=Path);a.add_argument('old',type=Path);a.add_argument('prev',type=Path);a.add_argument('out',type=Path);a.add_argument('repeat',type=Path);p=a.parse_args();main(p.data,p.model,p.old,p.prev,p.out,p.repeat)
