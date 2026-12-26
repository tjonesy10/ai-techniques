"""Learn a provisional applicability gate over frozen strict one-cell proposals."""
import argparse,collections,hashlib,json,re,resource,time
from pathlib import Path
import numpy as np
from sklearn.linear_model import LogisticRegression
from tools.x253_cell import run as cellrun,header,tokens
from tools.x252_year_bind import yr,prompt,PROMPT
from tools.x251_finclarify import dump, sha, group, matrix
HEAD=re.compile(r'^(?:what (?:is|was|are|were|amount)|how much (?:is|was|are|were))\b',re.I)
def visible(data):
    _,events=cellrun(data); em={r['id']:r for r in events};rows=[]
    for doc in data:
        table=doc['table']['table']; ps=[p['text'] for p in sorted(doc['paragraphs'],key=lambda p:p['order'])]; g=sha(dump([table,ps]));h,ym=header(table)
        prev=None
        for t in sorted(doc['questions'],key=lambda t:t['order']):
            e=em[t['uid']]; p=e['pred']['strict']; temp=e['temporal'];q=(prev['question']+' '+t['question']) if temp else t['question'];prev=t
            if p is None:continue
            lab=str(table[p['row']][0]); hdr=str(table[h][p['col']]); cell=str(table[p['row']][p['col']])
            n=[int(temp),len(tokens(q)),len(tokens(lab)),len(yr(q)),len(table),p['row'],p['col'],h,len(table[p['row']]),sum(c in '0123456789' for c in cell),len(ym),len(tokens(lab))/max(1,len(tokens(q)))]
            gold=e['gold'];status='unknown' if not e['eligible'] else 'correct' if p['year'] in gold['years'] and p['value']==gold['value'] else 'wrong'
            rows.append(dict(id=t['uid'],g=g,q=q,h=lab+' '+hdr,n=n,y=int(status=='correct'),status=status,head=int(bool(HEAD.search(q.strip())))))
    return rows,len(events),sum(e['eligible'] for e in events)
def choose_threshold(p,y):
    ok=[(int((p>=t).sum()),float(t)) for t in np.arange(50,100)/100 if (p>=t).sum()>=10 and y[p>=t].mean()>=.90]
    return max(ok)[1] if ok else None
def counts(rows,pred):
    c=collections.Counter()
    for r,p in zip(rows,pred):
        if p:c['released_'+r['status']]+=1
        else:c['held_'+r['status']]+=1
    n=sum(c['released_'+s] for s in ['correct','wrong','unknown'])
    return dict(c,route_count=n,precision=c['released_correct']/n if n else None,correct_retention=c['released_correct']/sum(r['y'] for r in rows),candidate_coverage=n/len(rows))
def run(train,val,out):
    start=time.process_time();tr,_,_=visible(train);va,total,eligible=visible(val);banned={sha(dump([d['table']['table'],[p['text'] for p in sorted(d['paragraphs'],key=lambda p:p['order'])]])) for d in val}
    fit=[r for r in tr if r['g'] not in banned and group(r['g'])!=0];cal=[r for r in tr if r['g'] not in banned and group(r['g'])==0];yy=np.array([r['y'] for r in fit]);cy=np.array([r['y'] for r in cal]); rec={r['id']:{'g':r['g'],'status':r['status'],'score':{},'pred':{'strict_all':1,'hold_all':0,'head':r['head']}} for r in va}
    mods={};timing={}
    for k,fields in [('question',['q']),('rich',['q','h','n'])]:
        s=time.process_time();x,a=matrix(fit,fields);model=LogisticRegression(C=1,class_weight='balanced',solver='liblinear',random_state=0,max_iter=1000).fit(x,yy);fit_s=time.process_time()-s
        s=time.process_time();cx,_=matrix(cal,fields,a);vx,_=matrix(va,fields,a);cp=model.predict_proba(cx)[:,1];vp=model.predict_proba(vx)[:,1];t=choose_threshold(cp,cy)
        mods[k]=dict(fields=fields,transforms=a,coef=model.coef_[0].tolist(),intercept=float(model.intercept_[0]),threshold=t)
        for r,p in zip(va,vp):
            x=rec[r['id']];x['score'][k]=float(p);x['pred'][k]=int(p>=.5);x['pred'][k+'_cal']=int(t is not None and p>=t)
        timing[k]=dict(fit_cpu_s=fit_s,score_cpu_s=time.process_time()-s,calibration=counts(cal,cp>=t if t is not None else np.zeros(len(cal),dtype=bool)))
    pol={k:counts(va,[rec[r['id']]['pred'][k] for r in va]) for k in next(iter(rec.values()))['pred']}
    out.mkdir(parents=True,exist_ok=True)
    for k,v in [('models',mods),('receipts',rec)]:(out/(k+'.json')).write_text(dump(v))
    census={k:dict(rows=len(rs),correct=sum(r['y'] for r in rs),groups=len({r['g'] for r in rs}),statuses=collections.Counter(r['status'] for r in rs)) for k,rs in [('train',tr),('fit',fit),('cal',cal),('val',va)]}
    print(dump(dict(census=census,full_validation_rows=total,eligible_validation=eligible,policies=pol,thresholds={k:v['threshold'] for k,v in mods.items()},timing=timing,process_cpu_s=time.process_time()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_bytes=(out/'models.json').stat().st_size,model_sha256=sha(dump(mods)),receipt_sha256=sha(dump(rec)))))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('train');p.add_argument('val');p.add_argument('out');a=p.parse_args();run(json.loads(Path(a.train).read_text()),json.loads(Path(a.val).read_text()),Path(a.out))
