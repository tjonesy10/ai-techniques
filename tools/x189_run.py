"""Joint, ordered candidate source pair ranking on pinned HiTab."""
import argparse,collections,gzip,hashlib,json,pathlib,pickle,resource,time,zipfile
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
def candidates(q,t,op,extra=()):
    coords,values=x.numeric_cells(t);texts=tree_cells(t,coords);f,b=x.role_features(q,t,op,coords,values,texts);bs=np.round(b,8).tolist()
    ordered=sorted(range(len(coords)),key=lambda i:(-bs[i],coords[i]));top=ordered[:20]
    for c in extra:
        i=coords.index(c)
        if i not in top:top.append(i)
    rp=paths(t['left_root'],0,t['texts']);cp=paths(t['top_root'],1,t['texts']);words=TOK.findall(q.lower());Q=set(words)-STOP
    tokens={i:prev.path_tokens(t,coords[i],rp,cp) for i in top};ranks={i:j/max(1,len(ordered)) for j,i in enumerate(ordered)}
    pairs=[];F=[];union=[];n=max(1,len(Q))
    for i in top:
        for j in top:
            if i==j or op=='/' and values[j]==0:continue
            ti,tj=tokens[i],tokens[j];u=ti|tj;v=ti&tj;ci,cj=coords[i],coords[j]
            other=[len(Q&u)/n,len(Q&v)/n,len(v)/max(1,len(u)),abs(ci[0]-cj[0])/max(1,len(t['texts'])),abs(ci[1]-cj[1])/max(1,len(t['texts'][ci[0]])),int(values[i]>values[j])-int(values[i]<values[j]),bs[i]+bs[j],min(bs[i],bs[j]),ranks[i],ranks[j]]
            pf=prev.features(words,[ti-tj,tj-ti],[values[i],values[j]],[ci,cj],op)
            F.append(np.concatenate((f[i],f[j],pf,other)));pairs.append((i,j));union.append(len(Q&u))
    return coords,values,bs,top,pairs,np.asarray(F,dtype=np.float32),union
def best(scores,pairs,coords):
    return sorted(range(len(pairs)),key=lambda k:(-scores[k],coords[pairs[k][0]],coords[pairs[k][1]]))
def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();start=time.perf_counter()
    pin=json.loads((ROOT/'runs/X189-heldout-001/source-manifest.json').read_text())
    for n,h in pin['hashes'].items():assert hashlib.sha256((a.hitab/n).read_bytes()).hexdigest()==h
    train=[json.loads(s) for s in (a.hitab/'train_samples.jsonl').read_text().splitlines()];test=[json.loads(s) for s in (a.hitab/'test_samples_qualitycheck.jsonl').read_text().splitlines()]
    assert len(train)==7417 and len(test)==1584 and not({q['table_id'] for q in train}&{q['table_id'] for q in test})
    F=[];Y=[];W=[];OX=[];OY=[];labels=[];rows=[];train_aug=0;fit0=time.perf_counter()
    with zipfile.ZipFile(a.hitab/'tables.zip') as z,threadpool_limits(limits=1):
        for q in train:
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));gold,_=prev.extract(q,t);labels.append('OTHER' if gold is None else gold[1])
            if gold is None:continue
            cs,op=gold;question=question_text(q['question']);coords,vals,bs,top,pairs,f,un=candidates(question,t,op,cs)
            train_aug+=int(len(top)>min(20,len(coords)));y=np.array([int((coords[i],coords[j])==cs) for i,j in pairs]);assert y.sum()==1
            F.append(f);Y.extend(y);W.extend(np.where(y==1,1.,1/max(1,len(y)-1)))
            pair=tuple(sorted(cs));inp=prev.input_pair(question,t,pair,op);OX.extend([prev.features(*inp),prev.features(*prev.reverse(inp))]);yy=int(pair[0]==cs[0]);OY.extend([yy,1-yy])
        F=np.concatenate(F);Y=np.asarray(Y);W=np.asarray(W);assert int(Y.sum())==418
        intent=make_pipeline(TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=12000,sublinear_tf=True),LogisticRegression(class_weight='balanced',C=1,random_state=2026,max_iter=300,solver='lbfgs')).fit([question_text(q['question']) for q in train],labels)
        orient=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs')).fit(OX,OY)
        lr=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs')).fit(F,Y,logisticregression__sample_weight=W)
        boost=HistGradientBoostingClassifier(max_iter=80,max_leaf_nodes=15,learning_rate=.1,l2_regularization=1,early_stopping=False,random_state=2026).fit(F,Y,sample_weight=W)
        dims=F.shape[1];count=len(Y);fit=time.perf_counter()-fit0;del F,Y,W
        score0=time.perf_counter();time_parts=collections.Counter()
        for q in test:
            assert time.perf_counter()-start<240 and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss<3*1024**2
            begin=time.perf_counter();question=question_text(q['question']);t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));probs=dict(zip(intent.classes_,np.round(intent.predict_proba([question])[0],10).tolist()))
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
        score=time.perf_counter()-score0
    a.out.mkdir(parents=True,exist_ok=True);raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();(a.out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    models=dict(intent=intent,orient=orient,lr=lr,boost=boost);stats=dict(train_classes=dict(collections.Counter(labels)),train_pairs=count,train_augmented=train_aug,feature_dims=dims,fit_s=fit,score_s=score,score_components_s=dict(time_parts),total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_bytes={k:len(pickle.dumps(v,protocol=5)) for k,v in models.items()},model_sha256={k:hashlib.sha256(pickle.dumps(v,protocol=5)).hexdigest() for k,v in models.items()},receipt_sha256=hashlib.sha256(raw).hexdigest());(a.out/'timing.json').write_text(json.dumps(stats,indent=2)+'\n');print(stats)
if __name__=='__main__':main()
