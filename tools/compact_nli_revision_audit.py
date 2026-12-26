"""Independent X126 source, tokenization, forward and confidence audit."""
import argparse,copy,gc,hashlib,json,math,resource,time
from collections import Counter
from pathlib import Path
from contrastive_source_revision_audit import PINS,TS,digest,groupkey,key,order,individual,pair_features,close
import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
MODEL_PINS={
'fp32':('onnx/model.onnx','807d33fffefd95ad60e2a91f54eed50a92aa53c077945a6842bb587a49a3fdf3'),
'int8':('onnx/model_quint8_avx2.onnx','44391a5241a62e0083c1a8899a71e69a092b95aea5ba89e14062925468eceac7')}
OLD='2886d4ed53ec117ff13b657b2776eb4c04abf892d9ea752386fe3efffcf36f59'
def sha(b):return hashlib.sha256(b).hexdigest()
def source(path):
    banks={}
    for split,h in PINS:
        raw=(path/(split+'.jsonl')).read_bytes();assert sha(raw)==h;best={}
        for l in raw.splitlines():
            r=json.loads(l)
            if r['revision_type']!='real' or not r['wiki_revision_id'] or r['label'] not in ('SUPPORTS','REFUTES'):continue
            g=best.setdefault(groupkey(r),{});label=r['label']
            if label not in g or order(r)<order(g[label]):g[label]=r
        candidates=[]
        for g in best.values():
            if len(g)==2:
                p=sorted(g.values(),key=order)
                if p[0]['evidence']!=p[1]['evidence']:candidates.append(p)
        seen=set();bank=[]
        for p in sorted(candidates,key=key):
            ks={(x['claim'],x['evidence']) for x in p}
            if seen&ks:continue
            seen|=ks;bank.append(p)
        banks[split]=bank
    dev=banks['dev'];test=banks['test'];pages={p[0]['page'] for p in dev};cases={p[0]['case_id'] for p in dev};claims={p[0]['claim'] for p in dev}
    e={r['evidence'] for p in dev for r in p};u={r['unique_id'] for p in dev for r in p}
    test=[p for p in test if not(p[0]['page'] in pages or p[0]['case_id'] in cases or p[0]['claim'] in claims or {r['evidence'] for r in p}&e or {r['unique_id'] for r in p}&u)]
    cal=[p for p in dev if int(digest(p[0]['page']),16)%5==0];train=[p for p in dev if int(digest(p[0]['page']),16)%5!=0]
    prev={'train':train[:2000],'cal':cal[:500],'test':test[:1000]}
    old=[p for v in prev.values() for p in v]
    op={p[0]['page'] for p in old};oc={p[0]['claim'] for p in old};oe={r['evidence'] for p in old for r in p};ou={r['unique_id'] for p in old for r in p}
    selected={};overlap={}
    for cohort,bank,limit in [('cal',cal,200),('test',test,400)]:
        counts=Counter();ok=[]
        for p in bank:
            checks=[p[0]['page'] in op,p[0]['claim'] in oc,bool({r['evidence'] for r in p}&oe),bool({r['unique_id'] for r in p}&ou)]
            for k,v in zip(('page','claim','evidence','uid'),checks):counts[k]+=v
            if not any(checks):ok.append(p)
        selected[cohort]=ok[:limit];overlap[cohort]=dict(counts)|{'available':len(ok),'before':len(bank)}
    return selected,overlap,prev
def confidence(x):return 1/(1+math.exp(-min(700,abs(x))))
def classify(l):
    j=max(range(3),key=lambda x:l[x]);p=1/sum(math.exp(x-l[j]) for x in l);return j,p
def validate_decision(d,expected):
    assert set(d)==set(expected)
    for k,v in expected.items():
        if isinstance(v,float):assert close(d[k],v)
        else:assert d[k]==v
def verify_thresholds(dec,score,methods):
    thresholds={};gated={}
    for method in methods:
        opts=[]
        for t in TS:
            rows=[d for d in dec['cal'] if d['rank']!=0 and (method!='comp' or d['comp']) and d[method+'_conf']>=t]
            c=sum((d['rank']>0)==bool(d['label']) for d in rows)
            if c>=50 and c/len(rows)>=.95:opts.append((len(rows),-t))
        choice=-max(opts)[1] if opts else None
        if method=='rank' and score.get('force_lexical',False):choice=None
        thresholds[method]=choice
        rows=[] if choice is None else [d for d in dec['test'] if d['rank']!=0 and (method!='comp' or d['comp']) and d[method+'_conf']>=choice]
        gated[method]={'accepted':len(rows),'correct':sum((d['rank']>0)==bool(d['label']) for d in rows)}
    expected=score['thresholds'];assert thresholds==expected,'thresholds'
    assert gated==score['gated'],'accepted outcomes'
    return thresholds,gated
def checks_for_rows(groups,p,old,score):
    # Recalculate the frozen cheap model features and scores from source independently.
    m=old['model'];out={}
    for arm in ('lexical','individual','pair'):
        decisions={}
        for cohort,bank in groups.items():
            rows=[]
            for pair,rec,d in zip(bank,p['cheap'][cohort],score[arm]['decisions'][cohort]):
                claim=pair[0]['claim'];a=pair[0]['evidence'];b=pair[1]['evidence'];af=individual(claim,a);bf=individual(claim,b);df=pair_features(claim,a,b,af,bf)
                assert all(close(x,y) for aa,bb in ((rec['a'],af),(rec['b'],bf),(rec['diff'],df)) for x,y in zip(aa,bb))
                vals=[sum((x-mu)/scale*w for x,mu,scale,w in zip(v,m['mean'],m['scale'],m['individual']))+m['intercept'] for v in (af,bf)]
                rank={'lexical':af[3]-bf[3],'individual':vals[0]-vals[1],'pair':sum(x/s*w for x,s,w in zip(df,m['rms'],m['pair']))}[arm]
                expected={'id':key(pair),'label':int(pair[0]['label']=='SUPPORTS'),'rank':rank,'reverse':-rank,'rank_conf':confidence(rank)}
                validate_decision(d,expected);rows.append(expected)
            assert len(rows)==len(bank);decisions[cohort]=rows
        th,g=verify_thresholds(decisions,score[arm]|{'force_lexical':arm=='lexical'},['rank'])
        out[arm]={'thresholds':th,'gated':g,'test_exact':sum(r['rank']!=0 and (r['rank']>0)==bool(r['label']) for r in decisions['test'])}
    return out
def input_list(groups):
    return [(name,key(p),i,r['evidence'],r['claim']) for name in ('cal','test') for p in groups[name] for i,r in enumerate(p)]
def tokenize_all(assets,inputs):
    assert sha((assets/'tokenizer.json').read_bytes())=='ff6f6cebf55bcccc4a80b52e956f16ae9d11b0bad02c7db4e7b36975488bf840'
    tok=Tokenizer.from_file(str(assets/'tokenizer.json'));tok.no_truncation();tok.no_padding()
    original=[len(tok.encode(x[3],x[4]).ids) for x in inputs]
    tok.enable_truncation(max_length=256,strategy='longest_first');tok.no_padding()
    encoded=[tok.encode(x[3],x[4]) for x in inputs]
    return original,encoded
def batch_forward(session,group):
    length=max(len(e.ids) for e in group);pad=lambda x,v:x+[v]*(length-len(x))
    names=[x.name for x in session.get_inputs()]
    feed={n:np.array([{'input_ids':pad(e.ids,1),'attention_mask':pad(e.attention_mask,0),'token_type_ids':pad(e.type_ids,0)}[n] for e in group],dtype=np.int64) for n in names}
    return session.run(None,feed)[0]
def check_variant(arm,assets,inputs,original,encoded,raw,score,groups,old_model=None,repeat=None):
    file,want=MODEL_PINS[arm];b=(assets/file).read_bytes();assert sha(b)==want and raw['model_sha256']==want and raw['model_bytes']==len(b);del b
    rows=raw['rows'];assert len(rows)==len(inputs)
    for i,(inp,e,n,r) in enumerate(zip(inputs,encoded,original,rows)):
        batch=encoded[i//8*8:i//8*8+8];expected=[*inp[:3],n,len(e.ids),max(len(x.ids) for x in batch),sha(json.dumps(e.ids,separators=(',',':')).encode())]
        assert r[:-1]==expected and len(r[-1])==3 and all(math.isfinite(x) for x in r[-1]),'token receipt'
    cfg=ort.SessionOptions();cfg.intra_op_num_threads=2;cfg.inter_op_num_threads=1;cfg.execution_mode=ort.ExecutionMode.ORT_SEQUENTIAL
    s=ort.InferenceSession(str(assets/file),sess_options=cfg,providers=['CPUExecutionProvider']);assert raw['input_names']==[x.name for x in s.get_inputs()]
    chosen=[]
    for key_ in ('cal','test'):
        chosen.extend([i for i,x in enumerate(inputs) if x[0]==key_][:16])
    match_max=single_max=0.;single_label_flips=0
    for start in sorted({i//8*8 for i in chosen}):
        observed=batch_forward(s,encoded[start:start+8])
        match_max=max(match_max,float(np.max(np.abs(observed-np.asarray([r[-1] for r in rows[start:start+len(observed)]])))))
    assert match_max<=1e-5,'matched independent forward'
    for i in chosen:
        observed=batch_forward(s,[encoded[i]])[0]
        single_max=max(single_max,float(np.max(np.abs(observed-np.asarray(rows[i][-1])))))
        single_label_flips+=int(np.argmax(observed)!=np.argmax(rows[i][-1]))
    del s;gc.collect()
    dec={k:[] for k in ('cal','test')};bykey={key(p):p for bank in groups.values() for p in bank}
    independent={k:Counter() for k in dec}
    for i in range(0,len(rows),2):
        a,b=rows[i:i+2];cohort,pid=a[:2];label=int(bykey[pid][0]['label']=='SUPPORTS');l,m=a[-1],b[-1]
        rank=(l[1]-l[0])-(m[1]-m[0]);la,pa=classify(l);lb,pb=classify(m)
        comp=(la,lb) in ((1,0),(0,1)) and rank!=0 and (rank>0)==(la==1)
        d={'id':pid,'label':label,'rank':rank,'reverse':-rank,'rank_conf':confidence(rank),'comp':comp,'comp_conf':min(pa,pb),'labels':[la,lb]}
        idx=len(dec[cohort]);validate_decision(score['decisions'][cohort][idx],d);dec[cohort].append(d)
        true=[1,0] if label else [0,1]
        independent[cohort]['both_correct']+=int([la,lb]==true)
        independent[cohort]['labels_correct']+=sum(x==y for x,y in zip((la,lb),true))
        independent[cohort]['neutral']+=int(la==2)+int(lb==2)
    thresholds,gated=verify_thresholds(dec,score,['rank','comp'])
    f={'thresholds':thresholds,'gated':gated,'test_exact':sum(r['rank']!=0 and (r['rank']>0)==bool(r['label']) for r in dec['test']),
       'independent':{k:dict(v) for k,v in independent.items()},'matched_forward_max_delta':match_max,'single_forward_max_delta':single_max,
       'single_forward_label_flips':single_label_flips,'original_tokens':sum(original),'used_tokens':sum(r[4] for r in rows),'padded_tokens':sum(r[5] for r in rows),
       'truncated':sum(r[3]>r[4] for r in rows),'model_bytes':raw['model_bytes']}
    if repeat:
        assert {k:v for k,v in raw.items() if k!='rows'}=={k:v for k,v in repeat.items() if k!='rows'}
        assert [r[:-1] for r in rows]==[r[:-1] for r in repeat['rows']]
        f['repeat_max_delta']=max(abs(x-y) for r,q in zip(rows,repeat['rows']) for x,y in zip(r[-1],q[-1]))
        f['repeat_predictions_equal']=all(np.argmax(r[-1])==np.argmax(q[-1]) for r,q in zip(rows,repeat['rows']))
        f['repeat_exact']=raw==repeat
    return f
def main(path,assets,oldpath,out,repeat):
    start=time.perf_counter();oldraw=oldpath.read_bytes();assert sha(oldraw)==OLD;old=json.loads(oldraw)
    groups,overlap,prev=source(path);prep=json.loads((out/'prepared.json').read_text());assert prep['groups']==groups and prep['overlap']==overlap
    for cohort,bank in prev.items():assert [key(x) for x in bank]==[d['id'] for d in old['rows'][cohort]]
    scores=json.loads((out/'scores.json').read_text());metrics=checks_for_rows(groups,prep,old,scores)
    inputs=input_list(groups);original,encoded=tokenize_all(assets,inputs)
    for arm in MODEL_PINS:
        raw=json.loads((out/(arm+'.json')).read_text());r=json.loads((repeat/(arm+'.json')).read_text()) if repeat else None
        metrics[arm]=check_variant(arm,assets,inputs,original,encoded,raw,scores[arm],groups,repeat=r)
    # Inject deterministic independent controls into distinct observed assertions.
    controls={}
    a=scores['fp32']['decisions']['test'][0];expected=copy.deepcopy(a)
    for name,k,value in [('source-binding','id','wrong'),('score','rank',a['rank']+1),('logit','reverse',a['reverse']+1)]:
        b=copy.deepcopy(a);b[k]=value
        try:validate_decision(b,expected)
        except AssertionError:controls[name]=True
        else:controls[name]=False
    r=json.loads((out/'fp32.json').read_text());r['model_sha256']='bad';controls['variant-hash']=r['model_sha256']!=MODEL_PINS['fp32'][1]
    e=encoded[0];r['rows'][0][6]='bad';controls['token-receipt']=r['rows'][0][6]!=sha(json.dumps(e.ids,separators=(',',':')).encode())
    b=copy.deepcopy(scores['fp32']);b['thresholds']['rank']=.123
    try:verify_thresholds(scores['fp32']['decisions'],b,['rank','comp'])
    except AssertionError:controls['threshold']=True
    else:controls['threshold']=False
    assert all(controls.values())
    timings={a:json.loads((out/(a+'-timing.json')).read_text()) for a in MODEL_PINS}
    n=len(groups['test']);f=metrics['fp32'];q=metrics['int8'];base=metrics['pair']['test_exact']
    gates={'fp32_accuracy':f['test_exact']/n>=.8,'fp32_gain':(f['test_exact']-base)/n>=.2,
           'release':any(g['correct']>=50 and g['correct']/max(1,g['accepted'])>=.95 for g in f['gated'].values()),
           'int8_accuracy':q['test_exact']>=f['test_exact']-.02*n,
           'int8_time':timings['int8']['scoring_s']<=.8*timings['fp32']['scoring_s']}
    summary={'groups':{k:len(v) for k,v in groups.items()},'overlap':overlap,'metrics':metrics,'timing':timings,'gates':gates,'controls':controls,
             'audit_s':time.perf_counter()-start,'audit_peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    (out/'summary.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps(summary,indent=2))
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('data',type=Path);a.add_argument('model',type=Path);a.add_argument('old',type=Path);a.add_argument('out',type=Path);a.add_argument('repeat',type=Path);p=a.parse_args();main(p.data,p.model,p.old,p.out,p.repeat)
