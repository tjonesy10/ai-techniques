"""Train a small cell scorer on HiTab, apply to AIT-QA without target fitting."""
import argparse, ast, collections, gzip, hashlib, itertools, json, pathlib, pickle, re, resource, time, zipfile
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from .x193_run import scores, normalized, norm
from .x172_run import toks
from .x176_run import paths, question_text
ROOT=pathlib.Path(__file__).resolve().parents[1]
ARMS=('axis','full','axis_lr','rich_lr')
def sha(b):return hashlib.sha256(b).hexdigest()
def body_hash(body):return sha(json.dumps(body,sort_keys=True).encode())
def hitab(t):
    tab=t['texts'];r0=t['top_header_rows_num'];c0=t['left_header_columns_num']
    rp=paths(t['left_root'],0,tab);cp=paths(t['top_root'],1,tab)
    body=[row[c0:] for row in tab[r0:]];items=[]
    for i,row in enumerate(tab[r0:],r0):
        for j,v in enumerate(row[c0:],c0):
            if not str(v).strip():continue
            r=rp.get(i,((i,c0-1),) if c0 else ());c=cp.get(j,((r0-1,j),) if r0 else ())
            items.append(((i-r0,j-c0),str(v),[str(tab[a][b]) for a,b in r if b<len(tab[a])],[str(tab[a][b]) for a,b in c if b<len(tab[a])]))
    return body,items,(r0,c0)
def aitqa(t):
    body=t['data'];rh=t['row_header'];ch=t['column_header']
    if (rh and len(rh)!=len(body)) or any(len(row)!=len(ch) for row in body):return body,[],(0,0)
    return body,[((i,j),v,rh[i] if rh else [],ch[j]) for i,row in enumerate(body) for j,v in enumerate(row) if v.strip()],(0,0)
def source_label(q,items,offset):
    if q['aggregation']!=['none']:return None
    ls=q['linked_cells']['quantity_link'].get('[ANSWER]',{})
    if len(ls)!=1:return None
    try:c=ast.literal_eval(next(iter(ls)))
    except (ValueError,SyntaxError,TypeError):return None
    if not isinstance(c,tuple) or len(c)!=2 or any(type(x)!=int for x in c):return None
    c=tuple(a-b for a,b in zip(c,offset))
    return c if c in {x[0] for x in items} else None
def evidence(item):return ' | '.join([' '.join(item[2]),' '.join(item[3]),item[1]])
YEAR=re.compile(r'(?<!\w)(?:19|20)\d{2}(?!\w)')
def features(question,body,items):
    docs=[[' '.join(x[2]) for x in items],[' '.join(x[3]) for x in items],[x[1] for x in items],[evidence(x) for x in items],[x[2][-1] if x[2] else '' for x in items],[x[3][-1] if x[3] else '' for x in items]]
    raw=[scores(question,d) for d in docs];ns=[normalized(s) for s in raw]
    q=toks(question);Q=set(q);B=set(zip(q,q[1:]));Y=set(YEAR.findall(question));den=max(1,len(Q));rows={};cols={}
    for c,v,r,h in items:rows[c[0]]=r[-1] if r else '';cols[c[1]]=h[-1] if h else ''
    rc=collections.Counter(rows.values());cc=collections.Counter(cols.values());out=[]
    for idx,(c,v,r,h) in enumerate(items):
        rr=toks(docs[0][idx]);hh=toks(docs[1][idx]);R=set(rr);H=set(hh);V=set(toks(v));RY=set(YEAR.findall(docs[0][idx]));HY=set(YEAR.findall(docs[1][idx]))
        out.append([*(n[idx] for n in ns),
                    *(len(Q&S)/den for S in (R,H,V,R|H)),
                    *(len(Q&S)/max(1,len(Q|S)) for S in (R,H,R|H)),
                    len(B&set(zip(rr,rr[1:])))/max(1,len(B)),len(B&set(zip(hh,hh[1:])))/max(1,len(B)),
                    len(Y&RY)/max(1,len(Y)),len(Y&HY)/max(1,len(Y)),int(bool(Y and RY and not Y&RY)),int(bool(Y and HY and not Y&HY)),
                    min(len(r),8)/8,min(len(h),8)/8,int(rc[rows[c[0]]]>1),int(cc[cols[c[1]]]>1),c[0]/max(1,len(body)),c[1]/max(1,max(map(len,body),default=0))])
    F=np.array(out,dtype=np.float64).reshape(-1,25)
    return F,raw[3]
def ranked(items,s):
    return sorted([[list(item[0]),round(float(v),8),len(evidence(item).encode())] for item,v in zip(items,s)],key=lambda v:(-v[1],v[0]))[:5]
def params(model):
    s,m=model[0],model[1]
    return dict(mean=s.mean_.tolist(),scale=s.scale_.tolist(),coef=m.coef_[0].tolist(),intercept=float(m.intercept_[0]))
def release(row,arm,gate):
    if gate is None:return None
    ranks=row[arm];p,m=gate
    return ranks[0][0] if len(ranks)>=2 and ranks[0][1]>=p and round(ranks[0][1]-ranks[1][1],8)>=m else None
def select(rows,golds,arm):
    opts=[]
    for p,m in itertools.product((.2,.4,.6,.8,.9),(.0,.05,.1,.2)):
        out=[release(r,arm,(p,m)) for r in rows];a=sum(v is not None for v in out);c=sum(v is not None and tuple(v)==g for v,g in zip(out,golds))
        if a>=30 and c/a>=.9:opts.append((-c,a-c,p,m,a))
    if not opts:return {'gate':None,'correct':0,'accepted':0,'qualified':0}
    c,w,p,m,a=min(opts);return {'gate':[p,m],'correct':-c,'accepted':a,'qualified':len(opts)}
def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('aitqa',type=pathlib.Path);p.add_argument('output',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X194-heldout-001/source-manifest.json').read_text())
    for path,hashes in ((a.hitab,pin['hitab']['hashes']),(a.aitqa,pin['aitqa']['hashes'])):
        for fn,h in hashes.items():assert sha((path/fn).read_bytes())==h
    qs=lambda path:[json.loads(x) for x in path.read_text().splitlines()]
    train,dev=[qs(a.hitab/'data'/f'{s}_samples.jsonl') for s in ('train','dev')];target=qs(a.aitqa/'raw_data/aitqa_questions.jsonl');tt={t['id']:aitqa(t) for t in qs(a.aitqa/'raw_data/aitqa_tables.jsonl')}
    assert len(train)==7417 and len(target)==515 and not({q['table_id'] for q in train}&{q['table_id'] for q in dev})
    X=[];Y=[];W=[];counter=collections.Counter();timings=collections.Counter()
    with zipfile.ZipFile(a.hitab/'data/tables.zip') as z,threadpool_limits(limits=1):
        ids={q['table_id'] for q in train+dev};tables={i:hitab(json.loads(z.read('tables/raw/'+i+'.json'))) for i in ids}
        bad={body_hash(tables[q['table_id']][0]) for q in dev}|{body_hash(b) for b,_,_ in tt.values()}
        for q in train:
            body,items,off=tables[q['table_id']]
            if body_hash(body) in bad:counter['overlap']+=1;continue
            g=source_label(q,items,off)
            if g is None:counter['ineligible']+=1;continue
            F,_=features(question_text(q['question']),body,items);y=np.array([int(c==g) for c,*_ in items])
            assert y.sum()==1
            X.append(F);Y.extend(y);W.extend(np.where(y==1,1.,1/max(1,len(y)-1)));counter['eligible']+=1
            assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
        X=np.concatenate(X);Y=np.asarray(Y);W=np.asarray(W);assert len(X)==len(Y) and int(Y.sum())==counter['eligible']
        n=len(Y);models={}
        for arm,F in [('axis_lr',X[:,:4]),('rich_lr',X)]:
            t0=time.perf_counter();models[arm]=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs')).fit(F,Y,logisticregression__sample_weight=W);timings[arm+'_fit_s']=time.perf_counter()-t0
        train_s=time.perf_counter()-start;del X,Y,W
        def score(q,body,items):
            begin=time.perf_counter();F,full=features(question_text(q['question']),body,items);s={'axis':F[:,0]+F[:,1]+.25*F[:,2],'full':full};timings['feature_s']+=time.perf_counter()-begin
            for arm,model in models.items():
                begin=time.perf_counter();s[arm]=model.predict_proba(F[:,:4] if arm=='axis_lr' else F)[:,1] if len(F) else [];timings[arm+'_score_s']+=time.perf_counter()-begin
            return {'id':q['id'], 'scores':{k:[round(float(v),8) for v in vs] for k,vs in s.items()},'ranks':{k:ranked(items,vs) for k,vs in s.items()}}
        ds=[];golds=[]
        for q in dev:
            body,it,off=tables[q['table_id']];g=source_label(q,it,off)
            if g is not None:ds.append(score(q,body,it));golds.append(g)
        calibration={arm:select([r['ranks'] for r in ds],golds,arm) for arm in models}
        ts=[]
        for q in target:
            body,it,_=tt[q['table_id']];r=score(q,body,it);r['selected']={arm:release(r['ranks'],arm,calibration[arm]['gate']) for arm in models};ts.append(r)
    out={'dev':ds,'target':ts,'calibration':calibration}
    raw=json.dumps(out,sort_keys=True,separators=(',',':')).encode();ps=json.dumps({k:params(m) for k,m in models.items()},sort_keys=True,separators=(',',':')).encode()
    a.output.mkdir(parents=True,exist_ok=True);(a.output/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0));(a.output/'params.json').write_bytes(ps)
    result=dict(train_census=dict(counter),train_candidates=n,dev_eligible=len(ds),target_total=len(ts),train_total_s=train_s,component_s=dict(timings),total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_bytes={k:len(pickle.dumps(v,protocol=5)) for k,v in models.items()},model_parameter_sha256=sha(ps),receipt_sha256=sha(raw),calibration=calibration)
    (a.output/'timing.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
if __name__=='__main__':main()
