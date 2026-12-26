"""Compact cell ranker from weak TagOp coordinate labels; no gold test inputs."""
import argparse,collections,gzip,hashlib,json,math,pathlib,pickle,re,resource,time
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
from . import x174_run as b
from .x172_run import toks
OUT=pathlib.Path(__file__).resolve().parents[1]/'runs/X175-heldout-001'
def full_scores(q,items):
    q=sorted(set(toks(q)));bags=[collections.Counter(toks(x[2])) for x in items]
    n=len(bags);avg=sum(sum(x.values()) for x in bags)/max(1,n) or 1
    df=collections.Counter(k for bag in bags for k in bag);idf={k:math.log1p((n-df[k]+.5)/(df[k]+.5)) for k in q}
    return np.array([sum(idf[k]*2.5*bag[k]/(bag[k]+1.5*(.25+.75*sum(bag.values())/avg)) for k in q if bag[k]) for bag in bags],dtype=np.float64)
def features(question,table):
    arms={a:b.cells(table,a) for a in b.ARMS};items=arms['fill'];coords=[x[:2] for x in items]
    assert all([x[:2] for x in arm]==coords for arm in arms.values())
    scores={a:full_scores(question,v) for a,v in arms.items()};Q=set(toks(question));D=max(1,len(Q));years=set(b.YEAR.findall(question));heads=b.header_rows(table,'fill');mx=float(max(scores['fill'],default=0)) or 1.
    out=[]
    for idx,(i,j,text) in enumerate(items):
        value=str(table[i][j]);label=str(table[i][0]);heading=' '.join(h[j] if j<len(h) else '' for h in heads)
        L=set(toks(label));H=set(toks(heading));V=set(toks(value));F=set(toks(text));hy=set(b.YEAR.findall(heading));numeric=bool(re.fullmatch(r'[+-]?(?:\d+(?:\.\d+)?|\.\d+)',re.sub(r'[$,%\s]','',value)))
        out.append([scores['fill'][idx],scores['fill'][idx]/mx,scores['header'][idx],len(Q&L)/D,len(Q&H)/D,len(Q&V)/D,len(Q&F)/max(1,len(Q|F)),len(years&hy)/max(1,len(years)),int(bool(years and hy and not years&hy)),int(bool(re.search(r'\d',value))),int(j==0),int(i<len(heads)),i/max(1,len(table)),j/max(1,len(table[i])),len(toks(text)),int(numeric)])
    return arms,scores,np.array(out,dtype=np.float64).reshape(-1,16)
def weak(q,table):
    pos=set();invalid=0
    for c in q['mapping'].get('table',[]):
        if not isinstance(c,list) or len(c)!=2 or not all(isinstance(x,int) for x in c):invalid+=1;continue
        i,j=c
        if not (0<=i<len(table) and 0<=j<len(table[i]) and str(table[i][j]).strip()):invalid+=1;continue
        pos.add((i,j))
    return pos,invalid
def rank(coords,s):
    return sorted([[i,j,round(float(v),8)] for (i,j),v in zip(coords,s)],key=lambda r:(-r[2],r[0],r[1]))[:10]
def main():
    p=argparse.ArgumentParser();p.add_argument('tatqa',type=pathlib.Path);p.add_argument('--repeat',action='store_true');a=p.parse_args()
    start=time.perf_counter();pin=json.loads((OUT/'source-manifest.json').read_text())
    for k,d in pin['hashes'].items():assert hashlib.sha256((a.tatqa/k).read_bytes()).hexdigest()==d
    train=json.loads((a.tatqa/'tatqa_tagop_train.json').read_text());test=json.loads((a.tatqa/'tatqa_dataset_test_gold.json').read_text());assert len(train)==2201 and len(test)==277 and not({x['table']['uid'] for x in train}&{x['table']['uid'] for x in test})
    begin=time.perf_counter();xs=[];ys=[];invalid=0;questions=0;positive_questions=0
    with threadpool_limits(limits=1):
        for x in train:
            table=x['table']['table']
            for q in x['questions']:
                arms,_,f=features(q['question'],table);pos,bad=weak(q,table);invalid+=bad;questions+=1;positive_questions+=bool(pos);xs.append(f);ys.extend(int(v[:2] in pos) for v in arms['fill'])
        X=np.concatenate(xs);y=np.array(ys,dtype=np.int8);del xs,ys
        assert questions==13215 and X.shape==(len(y),16)
        model=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs'));model.fit(X,y);fit_s=time.perf_counter()-begin
        rows=[];prep=score=0.
        for x in test:
            table=x['table']['table']
            for q in x['questions']:
                t=time.perf_counter();arms,scores,f=features(q['question'],table);coords=[x[:2] for x in arms['fill']]
                ranks={arm:rank(coords,v) for arm,v in scores.items()};prep+=time.perf_counter()-t
                t=time.perf_counter();ls=np.round(model.predict_proba(f)[:,1],8).tolist() if len(f) else [];ranks['learned']=rank(coords,ls);score+=time.perf_counter()-t
                rows.append(dict(id=q['uid'],ranks=ranks,learned=ls))
    assert len(rows)==1663
    raw=json.dumps(rows,separators=(',',':'),sort_keys=True).encode();(OUT/(('repeat' if a.repeat else 'receipts')+'.json.gz')).write_bytes(gzip.compress(raw,mtime=0))
    timing=dict(train_questions=questions,positive_questions=positive_questions,train_candidates=len(y),train_positive_cells=int(y.sum()),invalid_train_mappings=invalid,feature_dimensions=X.shape[1],model_pickle_bytes=len(pickle.dumps(model,protocol=5)),iterations=model[-1].n_iter_.tolist(),fit_s=fit_s,test_feature_and_baseline_s=prep,test_learned_score_s=score,total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,receipt_bytes=len(raw))
    (OUT/('repeat-timing.json' if a.repeat else 'timing.json')).write_text(json.dumps(timing,indent=2)+'\n');print(timing)
if __name__=='__main__':main()
