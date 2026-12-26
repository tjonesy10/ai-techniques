"""Independent transfer of the X175 frozen feature/ranking recipe to HiTab."""
import argparse, gzip, hashlib, json, pathlib, pickle, resource, time, zipfile
import numpy as np
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from threadpoolctl import threadpool_limits
from . import x175_run as prev
from . import x174_run as baseline

ROOT=pathlib.Path(__file__).resolve().parents[1]
ARMS=('flat','header','fill','learned','tree')

def paths(root,axis,table):
    choices={}
    def visit(node,path):
        r,c=node['row_index'],node['column_index']
        if r>=0 and c>=0:
            assert 0<=r<len(table) and 0<=c<len(table[r])
            path=path+((r,c),); index=(r,c)[axis]
            choices.setdefault(index,[]).append(path)
        for child in node.get('children',[]):visit(child,path)
    visit(root,())
    return {i: min(v,key=lambda p:(-len(p),p)) for i,v in choices.items()}

def tree_cells(t,coords):
    table=t['texts']; rp=paths(t['left_root'],0,table); cp=paths(t['top_root'],1,table)
    out=[]
    for i,j in coords:
        row=[str(table[r][c]) for r,c in rp.get(i,((i,0),))]
        col=[str(table[r][c]) for r,c in cp.get(j,((0,j),)) if c<len(table[r])]
        out.append((i,j,' | '.join(row+col+[str(table[i][j])])))
    return out

def question_text(value):
    if isinstance(value,str):return value
    assert isinstance(value,list) and len(value)==1 and isinstance(value[0],str)
    return value[0]

def train(src):
    xs=[]; ys=[]
    for x in json.loads(src.read_text()):
        t=x['table']['table']
        for q in x['questions']:
            arms,_,f=prev.features(q['question'],t)
            pos,_=prev.weak(q,t);xs.append(f);ys.extend(int(v[:2] in pos) for v in arms['fill'])
    X=np.concatenate(xs);y=np.array(ys,dtype=np.int8)
    assert X.shape==(425773,16) and int(y.sum())==18080
    model=make_pipeline(StandardScaler(),LogisticRegression(C=1,random_state=2026,max_iter=300,solver='lbfgs'))
    model.fit(X,y);return model

def main():
    p=argparse.ArgumentParser();p.add_argument('hitab',type=pathlib.Path);p.add_argument('tatqa',type=pathlib.Path);p.add_argument('out',type=pathlib.Path)
    a=p.parse_args(); start=time.perf_counter(); pin=json.loads((ROOT/'runs/X176-heldout-001/source-manifest.json').read_text())
    for n,h in pin['hashes'].items(): assert hashlib.sha256((a.hitab/n).read_bytes()).hexdigest()==h
    trainfile=a.tatqa/'tatqa_tagop_train.json';assert hashlib.sha256(trainfile.read_bytes()).hexdigest()==pin['train_hash']
    with threadpool_limits(limits=1):
        t=time.perf_counter(); model=train(trainfile);fit=time.perf_counter()-t
        fit_digest=hashlib.sha256(pickle.dumps(model,protocol=5)).hexdigest()
        rows=[];prep=score=tree_time=0.
        with zipfile.ZipFile(a.hitab/'tables.zip') as z:
            for line in (a.hitab/'test_samples_qualitycheck.jsonl').read_text().splitlines():
                q=json.loads(line); t=json.loads(z.read('tables/raw/'+q['table_id']+'.json')); question=question_text(q['question'])
                start1=time.perf_counter();arms,scores,f=prev.features(question,t['texts']);coords=[x[:2] for x in arms['fill']]
                ranks={k:prev.rank(coords,v) for k,v in scores.items()};prep+=time.perf_counter()-start1
                start1=time.perf_counter(); ls=np.round(model.predict_proba(f)[:,1],8).tolist() if len(f) else [];ranks['learned']=prev.rank(coords,ls);score+=time.perf_counter()-start1
                start1=time.perf_counter();tc=tree_cells(t,coords);ranks['tree']=baseline.rank(question,tc);tree_time+=time.perf_counter()-start1
                rows.append(dict(id=q['id'],ranks=ranks,learned=ls))
    assert len({r['id'] for r in rows})==len(rows)
    raw=json.dumps(rows,sort_keys=True,separators=(',',':')).encode();a.out.mkdir(parents=True,exist_ok=True)
    (a.out/'receipts.json.gz').write_bytes(gzip.compress(raw,mtime=0))
    timing=dict(n=len(rows),fit_s=fit,feature_and_baselines_s=prep,learned_score_s=score,tree_s=tree_time,total_s=time.perf_counter()-start,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,model_pickle_bytes=len(pickle.dumps(model,protocol=5)),model_sha256=fit_digest,receipt_sha256=hashlib.sha256(raw).hexdigest())
    (a.out/'timing.json').write_text(json.dumps(timing,indent=2)+'\n');print(timing)
if __name__=='__main__': main()
