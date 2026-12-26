"""End-to-end bounded binary formula proposal; no test annotations in model inputs."""
import argparse, collections, gzip, hashlib, json, math, pathlib, pickle, resource, time, zipfile
from fractions import Fraction
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from . import x177_run as prev
from . import x175_run as rank
from . import x174_run as b
from .x176_run import tree_cells,paths,question_text
from .x172_run import toks,TOK,STOP
ROOT=pathlib.Path(__file__).resolve().parents[1]

def numeric_cells(t):
    coords=[];values=[]
    for i,row in enumerate(t['texts']):
        for j,v in enumerate(row):
            try:n=prev.number(v)
            except (ValueError,ZeroDivisionError):continue
            coords.append((i,j));values.append(n)
    return coords,values
def role_features(question,t,op,coords,values,texts):
    if not coords:return np.empty((0,37),dtype=np.float64),np.empty(0)
    scores=rank.full_scores(question,texts);mx=float(max(scores)) or 1.
    rp=paths(t['left_root'],0,t['texts']);cp=paths(t['top_root'],1,t['texts'])
    words=TOK.findall(question.lower());Q=set(words)-STOP;n=max(1,len(words));years=set(b.YEAR.findall(question));out=[]
    for idx,(i,j) in enumerate(coords):
        labels=prev.path_tokens(t,(i,j),rp,cp);pos=[k for k,w in enumerate(words) if w in labels];hy={w for w in labels if b.YEAR.fullmatch(w)}
        d=[int(op=='/'),scores[idx],scores[idx]/mx,len(Q&labels)/max(1,len(labels)),len(Q&labels)/max(1,len(Q)),min(pos,default=n)/n,sum(pos)/(len(pos)*n) if pos else 1.,i/max(1,len(t['texts'])),j/max(1,len(t['texts'][i])),int(values[idx]>0)-int(values[idx]<0),int(values[idx]==0),int(i<t['top_header_rows_num']),int(j<t['left_header_columns_num']),len(years&hy)/max(1,len(years)),int(bool(years and hy and not years&hy))]
        for cue in prev.CUES:
            k=words.index(cue) if cue in words else None
            d.extend([sum(v<k for v in pos)/max(1,len(pos)) if k is not None else 0.,sum(v>=k for v in pos)/max(1,len(pos)) if k is not None else 0.])
        out.append(d)
    return np.array(out,dtype=np.float64),scores
def make_lr():
    return make_pipeline(StandardScaler(),LogisticRegression(class_weight='balanced',C=1,random_state=2026,max_iter=300,solver='lbfgs'))
def proposal(op,coords,values,indices):
    if indices is None:return None
    i,j=indices
    if i==j or op=='/' and values[j]==0:return None
    ans=values[i]-values[j] if op=='-' else values[i]/values[j]
    return {'op':op,'coords':[coords[i],coords[j]],'value':str(ans)}
def top_pairs(coords,vals,op,p1,p2):
    n=len(coords)
    left=sorted(range(n),key=lambda j:(-p1[j],coords[j]))[:10]
    right=sorted(range(n),key=lambda j:(-p2[j],coords[j]))[:10]
    pairs=[]
    for i in left:
        for j in right:
            if i==j or op=='/' and vals[j]==0:continue
            score=round(math.log(max(1e-12,p1[i]))+math.log(max(1e-12,p2[j])),10)
            pairs.append((score,i,j))
    return sorted(pairs,key=lambda x:(-x[0],coords[x[1]],coords[x[2]]))
def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('out',type=pathlib.Path);a=p.parse_args();start=time.perf_counter();pin=json.loads((ROOT/'runs/X178-heldout-001/source-manifest.json').read_text())
    for n,h in pin['hashes'].items():assert hashlib.sha256((a.hitab/n).read_bytes()).hexdigest()==h
    train=[json.loads(s) for s in (a.hitab/'train_samples.jsonl').read_text().splitlines()];test=[json.loads(s) for s in (a.hitab/'test_samples_qualitycheck.jsonl').read_text().splitlines()]
    assert not({q['table_id'] for q in train}&{q['table_id'] for q in test})
    X=[];Y1=[];Y2=[];OX=[];OY=[];labels=[];rows=[];fit0=time.perf_counter()
    with zipfile.ZipFile(a.hitab/'tables.zip') as z,threadpool_limits(limits=1):
        for q in train:
            t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'));x,_=prev.extract(q,t)
            labels.append('OTHER' if x is None else x[1])
            if x is None:continue
            ordered,op=x;question=question_text(q['question']);coords,vals=numeric_cells(t);assert all(c in coords for c in ordered)
            f,_=role_features(question,t,op,coords,vals,tree_cells(t,coords));X.append(f);Y1.extend(int(c==ordered[0]) for c in coords);Y2.extend(int(c==ordered[1]) for c in coords)
            pair=tuple(sorted(ordered));inp=prev.input_pair(question,t,pair,op);OX.extend([prev.features(*inp),prev.features(*prev.reverse(inp))]);y=int(pair[0]==ordered[0]);OY.extend([y,1-y])
        X=np.concatenate(X);assert X.shape[1]==37 and sum(Y1)==sum(Y2)==418
        intent=make_pipeline(TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=12000,sublinear_tf=True),LogisticRegression(class_weight='balanced',C=1,random_state=2026,max_iter=300,solver='lbfgs'))
        intent.fit([question_text(q['question']) for q in train],labels);r1=make_lr().fit(X,Y1);r2=make_lr().fit(X,Y2)
        orient=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs')).fit(OX,OY)
        fit=time.perf_counter()-fit0;score0=time.perf_counter();time_parts=collections.Counter()
        for q in test:
            begin=time.perf_counter();question=question_text(q['question']);t=json.loads(z.read('tables/raw/'+q['table_id']+'.json'))
            probs=dict(zip(intent.classes_,np.round(intent.predict_proba([question])[0],10).tolist()))
            op=min(('-','/'),key=lambda o:(-probs[o],o));gate=min(probs,key=lambda o:(-probs[o],o))!='OTHER' and probs[op]>=.70;time_parts['intent_and_load']+=time.perf_counter()-begin
            begin=time.perf_counter();coords,vals=numeric_cells(t);texts=tree_cells(t,coords);f,bs=role_features(question,t,op,coords,vals,texts);bs=np.round(bs,8).tolist();top=sorted(range(len(coords)),key=lambda k:(-bs[k],coords[k]))[:2];time_parts['candidate_features']+=time.perf_counter()-begin
            begin=time.perf_counter();numeric=orientation=None;os=None
            if len(top)==2:
                n1,n2=sorted(top,key=lambda j:(-vals[j],coords[j]));numeric=proposal(op,coords,vals,(n1,n2))
                canonical=sorted(top,key=lambda j:coords[j]);pair=tuple(coords[j] for j in canonical);inp=prev.input_pair(question,t,pair,op);p0,p1=orient.predict_proba([prev.features(*inp),prev.features(*prev.reverse(inp))])[:,1];os=round(float((p0+1-p1)/2),10)
                orientation=proposal(op,coords,vals,canonical if os>=.5 else canonical[::-1])
            time_parts['baseline_order']+=time.perf_counter()-begin;begin=time.perf_counter()
            p1=np.round(r1.predict_proba(f)[:,1],10).tolist() if len(f) else [];p2=np.round(r2.predict_proba(f)[:,1],10).tolist() if len(f) else [];pairs=top_pairs(coords,vals,op,p1,p2);learned=None;select=False
            if pairs:
                best,i,j=pairs[0];learned=proposal(op,coords,vals,(i,j));select=len(pairs)>1 and p1[i]>=.8 and p2[j]>=.8 and best-pairs[1][0]>=.5
            time_parts['learned_roles']+=time.perf_counter()-begin
            forced={'tree_numeric':numeric,'tree_orientation':orientation,'roles':learned};actual={k:v if gate else None for k,v in forced.items()};actual['selective']=learned if gate and select else None
            rows.append(dict(id=q['id'],probs=probs,op=op,gate=gate,coords=coords,bm=bs,role1=p1,role2=p2,orientation=os,forced=forced,actual=actual,pair_count=len(pairs)))
        score=time.perf_counter()-score0
    raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();a.out.mkdir(parents=True,exist_ok=True);(a.out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    models={'intent':intent,'role1':r1,'role2':r2,'orientation':orient}
    stats=dict(train_class_counts=dict(collections.Counter(labels)),role_train_candidates=len(Y1),role_train_positives=sum(Y1),feature_dims=37,fit_s=fit,score_s=score,score_components_s=dict(time_parts),total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_bytes={k:len(pickle.dumps(v,protocol=5)) for k,v in models.items()},model_sha256={k:hashlib.sha256(pickle.dumps(v,protocol=5)).hexdigest() for k,v in models.items()},receipt_sha256=hashlib.sha256(raw).hexdigest());(a.out/'timing.json').write_text(json.dumps(stats,indent=2)+'\n');print(stats)
if __name__=='__main__':main()
