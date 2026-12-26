"""Target FinQA training and separate development calibration."""
import argparse,collections,gzip,hashlib,itertools,json,pathlib,pickle,re,resource,time,zipfile
import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from . import x177_run as prev
from . import x178_run as x
from .x172_run import TOK,STOP
from .x176_run import paths,question_text,tree_cells
ROOT=pathlib.Path(__file__).resolve().parents[1]
from .x189_run import candidates,best
def adapted(table):
    return dict(texts=table,left_root={'row_index':-1,'column_index':-1,'children':[]},top_root={'row_index':-1,'column_index':-1,'children':[]},top_header_rows_num=1,left_header_columns_num=1)
def rawhash(row):return hashlib.sha256(json.dumps(row['table'],sort_keys=True).encode()).hexdigest()
def label(q,t):
    qa=q['qa'];s=qa['program'].strip()
    op,sep,tail=s.partition('(')
    if not sep or op.strip() not in ('subtract','divide') or not tail.endswith(')'):return None
    args=tail[:-1].split(',')
    if len(args)!=2:return None
    try:values=[prev.number(v) for v in args]
    except (ValueError,ZeroDivisionError):return None
    op='-' if op.strip()=='subtract' else '/'
    if values[0]==values[1] or op=='/' and values[1]==0:return None
    tags=list(qa['gold_inds'])
    if not tags or any(not re.fullmatch(r'table_\d+',x) for x in tags):return None
    rows={int(x.split('_')[1]) for x in tags}
    coords,vals=x.numeric_cells(t);out=[]
    for v in values:
        cs=[c for c,xv in zip(coords,vals) if xv==v]
        if len(cs)!=1 or min(cs[0])<=0 or cs[0][0] not in rows:return None
        out.append(cs[0])
    return tuple(out),op
def release(row,thresholds):
    if thresholds is None:return None
    p,s,m=thresholds;prob=row['probs'];op=row['op'];scores=row['boost']
    if min(prob,key=lambda o:(-prob[o],o))=='OTHER' or prob[op]<p or len(scores)<2:return None
    best,second=sorted(scores,reverse=True)[:2]
    return row['forced']['joint_boost'] if best>=s and round(best-second,10)>=m else None
def select(rows,source):
    target=[label(q,adapted(q['table'])) for q in source]
    ok=[]
    for thresholds in itertools.product((.40,.55,.70,.85),(.30,.50,.70,.80),(.00,.05,.10,.20)):
        accepted=correct=0
        for row,gold in zip(rows,target):
            v=release(row,thresholds)
            if v is None:continue
            accepted+=1;correct+=int(gold is not None and tuple(map(tuple,v['coords']))==gold[0] and v['op']==gold[1])
        if accepted>=10 and correct/accepted>=.9:ok.append((-correct,accepted-correct,thresholds,accepted))
    if not ok:return dict(thresholds=None,dev_accepted=0,dev_correct=0,qualified=0)
    correct,wrong,thresholds,accepted=min(ok)
    return dict(thresholds=list(thresholds),dev_accepted=accepted,dev_correct=-correct,qualified=len(ok))
def main():
    p=argparse.ArgumentParser();p.add_argument('finqa',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X191-heldout-001/source-manifest.json').read_text())
    for n,h in pin['finqa']['hashes'].items():assert hashlib.sha256((a.finqa/n).read_bytes()).hexdigest()==h
    tr,dev0,test=[json.loads((a.finqa/(s+'.json')).read_text()) for s in ('train','dev','test')]
    assert [len(tr),len(dev0),len(test)]==[6251,883,1147]
    dev_hash={rawhash(q) for q in dev0};test_hash={rawhash(q) for q in test}
    train=[q for q in tr if rawhash(q) not in dev_hash|test_hash];dev=[q for q in dev0 if rawhash(q) not in test_hash]
    F=[];Y=[];W=[];OX=[];OY=[];labels=[];rows=[];train_aug=0;fit0=time.perf_counter()
    with threadpool_limits(limits=1):
        for q in train:
            t=adapted(q['table']);gold=label(q,t);labels.append('OTHER' if gold is None else gold[1])
            if gold is None:continue
            cs,op=gold;question=q['qa']['question'];coords,vals,bs,top,pairs,f,un=candidates(question,t,op,cs)
            train_aug+=int(len(top)>min(20,len(coords)));y=np.array([int((coords[i],coords[j])==cs) for i,j in pairs]);assert y.sum()==1
            F.append(f);Y.extend(y);W.extend(np.where(y==1,1.,1/max(1,len(y)-1)))
            pair=tuple(sorted(cs));inp=prev.input_pair(question,t,pair,op);OX.extend([prev.features(*inp),prev.features(*prev.reverse(inp))]);yy=int(pair[0]==cs[0]);OY.extend([yy,1-yy])
        F=np.concatenate(F);Y=np.asarray(Y);W=np.asarray(W);assert int(Y.sum())==sum(v!='OTHER' for v in labels)
        intent=make_pipeline(TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=12000,sublinear_tf=True),LogisticRegression(class_weight='balanced',C=1,random_state=2026,max_iter=300,solver='lbfgs')).fit([q['qa']['question'] for q in train],labels)
        orient=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs')).fit(OX,OY)
        lr=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs')).fit(F,Y,logisticregression__sample_weight=W)
        boost=HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=15,learning_rate=.1,l2_regularization=1,early_stopping=False,random_state=2026).fit(F,Y,sample_weight=W)
        model_hashes={k:hashlib.sha256(pickle.dumps(v,protocol=5)).hexdigest() for k,v in dict(intent=intent,orient=orient,lr=lr,boost=boost).items()}
        dims=F.shape[1];count=len(Y);fit=time.perf_counter()-fit0;del F,Y,W
        score0=time.perf_counter();time_parts=collections.Counter()
        def score_split(source):
            rows=[]
            for q in source:
                assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
                begin=time.perf_counter();question=q['qa']['question'];t=adapted(q['table']);probs=dict(zip(intent.classes_,np.round(intent.predict_proba([question])[0],10).tolist()))
                op=min(('-','/'),key=lambda o:(-probs[o],o));gate=min(probs,key=lambda o:(-probs[o],o))!='OTHER' and probs[op]>=.70;time_parts['intent_load']+=time.perf_counter()-begin
                begin=time.perf_counter();coords,vals,bs,top,pairs,f,un=candidates(question,t,op);time_parts['features']+=time.perf_counter()-begin
                begin=time.perf_counter();num=ori=None;os=None
                if len(top)>=2:
                    pair0=top[:2];num=x.proposal(op,coords,vals,sorted(pair0,key=lambda j:(-vals[j],coords[j])));canon=sorted(pair0,key=lambda j:coords[j]);inp=prev.input_pair(question,t,tuple(coords[j] for j in canon),op);p0,p1=orient.predict_proba([prev.features(*inp),prev.features(*prev.reverse(inp))])[:,1];os=round(float((p0+1-p1)/2),10);ori=x.proposal(op,coords,vals,canon if os>=.5 else canon[::-1])
                base=None;simple=[k for k,(i,j) in enumerate(pairs) if (-vals[i],coords[i])<(-vals[j],coords[j])]
                if simple:
                    z0=min(simple,key=lambda k:(-un[k],-round(bs[pairs[k][0]]+bs[pairs[k][1]],8),coords[pairs[k][0]],coords[pairs[k][1]]));base=x.proposal(op,coords,vals,pairs[z0])
                time_parts['baselines']+=time.perf_counter()-begin
                begin=time.perf_counter();scores_lr=np.round(lr.predict_proba(f)[:,1],10).tolist() if pairs else [];scores_boost=np.round(boost.predict_proba(f)[:,1],10).tolist() if pairs else [];lorder=best(scores_lr,pairs,coords);border=best(scores_boost,pairs,coords)
                lp=x.proposal(op,coords,vals,pairs[lorder[0]]) if lorder else None;bp=x.proposal(op,coords,vals,pairs[border[0]]) if border else None
                sel=len(border)>1 and scores_boost[border[0]]>=.8 and round(scores_boost[border[0]]-scores_boost[border[1]],10)>=.2
                time_parts['learned_ranking']+=time.perf_counter()-begin
                forced=dict(tree_numeric=num,tree_orientation=ori,union=base,joint_lr=lp,joint_boost=bp);actual={k:v if gate else None for k,v in forced.items()};actual['selective']=bp if gate and sel else None
                rows.append(dict(id=q['id'],probs=probs,op=op,gate=gate,coords=coords,bm=bs,top=top,orientation=os,union=un,lr=scores_lr,boost=scores_boost,pair_count=len(pairs),forced=forced,actual=actual))
            return rows
        dev_rows=score_split(dev);cal=select(dev_rows,dev)
        rows=score_split(test)
        for row in rows:row['actual']['calibrated']=release(row,cal['thresholds'])
        score=time.perf_counter()-score0
    a.out.mkdir(parents=True,exist_ok=True);raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();(a.out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0));(a.out/'dev.json.gz').write_bytes(gzip.compress(json.dumps(dev_rows,sort_keys=True,separators=(',',':')).encode(),mtime=0));(a.out/'calibration.json').write_text(json.dumps(cal,sort_keys=True)+'\n')
    models=dict(intent=intent,orient=orient,lr=lr,boost=boost);stats=dict(train_retained=len(train),dev_retained=len(dev),calibration=cal,train_classes=dict(collections.Counter(labels)),train_pairs=count,train_augmented=train_aug,feature_dims=dims,fit_s=fit,score_s=score,score_components_s=dict(time_parts),total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_bytes={k:len(pickle.dumps(v,protocol=5)) for k,v in models.items()},model_sha256={k:hashlib.sha256(pickle.dumps(v,protocol=5)).hexdigest() for k,v in models.items()},receipt_sha256=hashlib.sha256(raw).hexdigest());(a.out/'timing.json').write_text(json.dumps(stats,indent=2)+'\n');print(stats)
if __name__=='__main__':main()
