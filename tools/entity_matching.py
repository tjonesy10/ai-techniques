"""Frozen X119 WDC pair classifier; predictions are proposals, not verified identity."""
import argparse,gzip,hashlib,json,re,resource,time,unicodedata,zipfile
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
try:
    from tools.longmemeval_evidence_retrieval import Mini,sha
except ModuleNotFoundError:
    from longmemeval_evidence_retrieval import Mini,sha
SOURCE='57fca0c66bd1d7a09298dfb5df4ed6428251487517e9cfbce209aad99388359d'
SPLITS={'train':'000un_train_small','valid':'000un_valid_small','seen':'000un_gs','half':'050un_gs','unseen':'100un_gs'}
ARMS={'lexical':list(range(12)),'dense':[12],'combined':list(range(13))}
GRID=[i/20 for i in range(1,20)]
GATE=[i/20 for i in range(10,20)]+[.975,.99]
def canon(x):return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFKC',x or '').casefold()))
def text(b,t):return ' '.join(x for x in (b or '',t or '') if x).strip()
def fields(r,side):return r['brand_'+side] or '',r['title_'+side] or ''
def jacc(a,b):return len(a&b)/len(a|b) if a or b else 0.
def grams(s):return {s[i:i+3] for i in range(len(s)-2)}
def code(w):return bool(re.search('[a-z]',w) and re.search('[0-9]',w))
def lex(b1,t1,b2,t2):
    x,y=canon(text(b1,t1)),canon(text(b2,t2));a,b=set(x.split()),set(y.split())
    cr1,cr2={z for z in a if code(z)},{z for z in b if code(z)}
    d1,d2={z for z in a if z.isdigit()},{z for z in b if z.isdigit()}
    bt1,bt2=canon(b1),canon(b2);tt1,tt2=canon(t1),canon(t2)
    return [jacc(a,b),jacc(grams(x),grams(y)),float(bool(tt1) and tt1==tt2),float(bool(bt1) and bt1==bt2),float(bool(bt1 and bt2)),jacc(cr1,cr2),float(bool(cr1 and cr2)),float(bool(cr1&cr2)),float(bool(cr1 and cr2 and not(cr1&cr2))),min(len(x),len(y))/max(len(x),len(y)) if x or y else 0.,len(a&b)/min(len(a),len(b)) if a and b else 0.,jacc(d1,d2)]
def load(src):
    assert sha(src)==SOURCE
    rows={}
    with zipfile.ZipFile(src) as z:
        for split,suffix in SPLITS.items():
            with gzip.GzipFile(fileobj=z.open('wdcproducts50cc50rnd'+suffix+'.json.gz')) as f:rows[split]=[json.loads(l) for l in f]
    assert [len(rows[s]) for s in SPLITS]==[2500,2500,4500,4500,4500]
    assert all(sum(r['label'] for r in val)==500 for val in rows.values())
    return rows
def metric(y,p):
    tp=int(np.sum((y==1)&p));fp=int(np.sum((y==0)&p));fn=int(np.sum((y==1)&~p));tn=int(np.sum((y==0)&~p))
    return {'tp':tp,'fp':fp,'fn':fn,'tn':tn,'f1':2*tp/(2*tp+fp+fn) if tp+fp+fn else 0.,'ppv':tp/(tp+fp) if tp+fp else 0.,'recall':tp/(tp+fn) if tp+fn else 0.}
def fit_threshold(y,p):
    f=[{'t':t,**metric(y,p>=t)} for t in GRID]
    g=[{'t':t,**metric(y,p>=t)} for t in GATE]
    best=max(f,key=lambda r:(r['f1'],r['t']))
    valid=[r for r in g if r['ppv']>=.98 and r['tp']>=50]
    safe=max(valid,key=lambda r:(r['tp'],r['t']))['t'] if valid else None
    return best['t'],safe,f,g
def run(src,assets,out,repeat):
    start=time.perf_counter();rows=load(src);load_s=time.perf_counter()-start
    if repeat:
        for s in ('seen','half','unseen'):
            rows[s]=sorted(rows[s],key=lambda r:(hashlib.sha256(('X119:'+r['pair_id']).encode()).digest(),r['pair_id']))[:32]
    out.mkdir(exist_ok=True,parents=True);model=Mini(assets);vects={};record_fields={};matrices={};times={};labels={};receipts={}
    for s in SPLITS:
        st=time.perf_counter();new={}
        for r in rows[s]:
            for side in ('left','right'):
                i=r['id_'+side];b,t=fields(r,side)
                if i in record_fields:assert record_fields[i]==(b,t),i
                else:record_fields[i]=(b,t)
                if i not in vects:new[i]=text(b,t)
        ids=list(new)
        if ids:
            z,meta=model.encode([new[i] for i in ids]);vects.update(zip(ids,z,strict=True))
        else:meta={'encode_s':0.,'tokens':0,'keys':0,'vector_bytes':0,'truncated':0}
        times[s]={'encode':meta,'unique_new':len(ids),'encode_total_s':time.perf_counter()-st}
        st=time.perf_counter()
        x=np.asarray([lex(*fields(r,'left'),*fields(r,'right'))+[float(vects[r['id_left']]@vects[r['id_right']])] for r in rows[s]],dtype=np.float64)
        y=np.asarray([r['label'] for r in rows[s]],dtype=np.int64)
        matrices[s]=x;labels[s]=y;times[s]['feature_s']=time.perf_counter()-st
        print(s,'new offers',len(ids),'elapsed',round(time.perf_counter()-start,2),flush=True)
    order=list(vects);np.savez_compressed(out/'vectors.npz',ids=np.asarray(order),vectors=np.stack([vects[i] for i in order]))
    models={};preds={s:{} for s in SPLITS}
    for arm,features in ARMS.items():
        st=time.perf_counter();classifier=LogisticRegression(C=1.,random_state=20261226,class_weight='balanced',max_iter=1000).fit(matrices['train'][:,features],labels['train'])
        fit_s=time.perf_counter()-st
        models[arm]={'features':features,'coef':classifier.coef_[0].tolist(),'intercept':float(classifier.intercept_[0]),'fit_s':fit_s,'bytes':classifier.coef_.nbytes+classifier.intercept_.nbytes}
        for s in SPLITS:
            t=time.perf_counter();preds[s][arm]=classifier.predict_proba(matrices[s][:,features])[:,1];times[s][arm+'_score_s']=time.perf_counter()-t
        best,safe,f,g=fit_threshold(labels['valid'],preds['valid'][arm]);models[arm].update(threshold=best,gate=safe,grid=f,gate_grid=g)
    for s in SPLITS:
        x=matrices[s];y=labels[s];rec=[]
        for i,r in enumerate(rows[s]):
            rec.append({'pair_id':r['pair_id'],'label':int(y[i]),'hard':r['is_hard_negative'],'features':x[i].tolist(),'prob':{a:float(preds[s][a][i]) for a in ARMS}})
        (out/(s+'.jsonl')).write_text(''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rec))
        receipts[s]={a:{'f1':metric(y,preds[s][a]>=models[a]['threshold']),'gate':metric(y,preds[s][a]>=models[a]['gate'] if models[a]['gate'] is not None else np.zeros(len(y),dtype=bool))} for a in ARMS}
        gate=models['combined']['gate'];guard=(preds[s]['combined']>=gate)&(x[:,7]>0)&(x[:,8]==0) if gate is not None else np.zeros(len(y),dtype=bool)
        receipts[s]['code_guard']=metric(y,guard)
    (out/'models.json').write_text(json.dumps(models,indent=2)+'\n');(out/'summary.json').write_text(json.dumps(receipts,indent=2)+'\n')
    (out/'timing.json').write_text(json.dumps({'load_s':load_s,'mini_setup_s':model.s,'model_bytes':model.model_bytes,'unique_offers':len(vects),'vector_cache_bytes':sum(v.nbytes for v in vects.values()),'feature_bytes':sum(v.nbytes for v in matrices.values()),'times':times,'elapsed_s':time.perf_counter()-start,'peak_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('assets',type=Path);p.add_argument('out',type=Path);p.add_argument('--repeat',action='store_true');a=p.parse_args();run(a.source,a.assets,a.out,a.repeat)
