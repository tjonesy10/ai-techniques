"""Pinned AG News two-specialist actual CPU cascade."""
import argparse, hashlib, json, gzip, base64, re, time
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from scipy.sparse import hstack
from sklearn.feature_extraction.text import HashingVectorizer
from sklearn.svm import LinearSVC

TRAIN_HASH="fc508d6d9868594e3da960a8cfeb63ab5a4746598b93428c224397080c1f52ee"
GRID=[0,.05,.1,.2,.3,.4,.5,.75,1,1.5,2,3,10]
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def h(x): return hashlib.sha256(x.encode()).digest()
def norm(s): return " ".join(s.casefold().split())
def dataset(path):
    tab=pq.read_table(path)
    return tab["text"].to_pylist(),np.asarray(tab["label"].to_pylist())
def split(x,y):
    seen=set();tr=[];dv=[]
    for c in range(4):
        chosen=[]
        for i in sorted(np.flatnonzero(y==c),key=lambda i:h(f"53:{i}")):
            n=norm(x[i])
            if n in seen: continue
            seen.add(n);chosen.append(int(i))
            if len(chosen)==4500: break
        assert len(chosen)==4500
        tr.extend(chosen[:4000]);dv.extend(chosen[4000:])
    return tr,dv,seen
def features(kind,x):
    if kind=="cheap": return HashingVectorizer(n_features=2**16,ngram_range=(1,1),norm="l2",alternate_sign=True).transform(x)
    a=HashingVectorizer(n_features=2**18,ngram_range=(1,2),norm="l2",alternate_sign=True).transform(x)
    b=HashingVectorizer(n_features=2**18,analyzer="char",ngram_range=(3,5),norm="l2",alternate_sign=True).transform(x)
    return hstack([a,b],format="csr")
def scores(kind,x,w):
    return np.asarray(features(kind,x)@w[0].T+w[1])
def predict(kind,x,w):
    s=scores(kind,x,w);p=s.argmax(1);top=np.sort(s,axis=1)[:,-2:];return p,top[:,1]-top[:,0]
def save_json(path,v):Path(path).write_text(json.dumps(v,indent=2)+"\n")
def write_rows(path,rows):
    raw=b"".join((json.dumps(r,separators=(",",":"))+"\n").encode() for r in rows)
    Path(path).write_bytes(base64.b64encode(gzip.compress(raw,mtime=0)))
    return hashlib.sha256(raw).hexdigest()
def getweights(output,kind):
    with np.load(output/f"{kind}.npz",allow_pickle=False) as f:return f["coef"],f["intercept"]
def train(trainpath,out):
    assert sha(trainpath)==TRAIN_HASH
    x,y=dataset(trainpath);assert len(x)==120000
    tr,dv,_=split(x,y);tx=[x[i] for i in tr];dx=[x[i] for i in dv]
    gold=y[dv];meta={"source_train_sha":TRAIN_HASH,"fit":{},"train_ids":tr,"dev_ids":dv}
    preds={}
    for kind in ("cheap","rich"):
        t=time.perf_counter()
        model=LinearSVC(C=1,random_state=53,max_iter=5000).fit(features(kind,tx),y[tr])
        fit=time.perf_counter()-t
        assert np.array_equal(model.classes_,np.arange(4)) and model.n_iter_<5000
        path=out/f"{kind}.npz";np.savez_compressed(path,coef=model.coef_,intercept=model.intercept_)
        w=getweights(out,kind)
        preds[kind]=predict(kind,dx,w)
        meta["fit"][kind]={"seconds":fit,"bytes":path.stat().st_size,"sha256":sha(path),"n_iter":int(model.n_iter_)}
    cp,margin=preds["cheap"];rp,_=preds["rich"]
    rich=int((rp==gold).sum());eligible=[]
    grid=[]
    for v in GRID:
        mask=margin>=v;correct=int((np.where(mask,cp,rp)==gold).sum())
        grid.append([v,int(mask.sum()),correct])
        if correct>=rich-.005*len(gold):eligible.append((int(mask.sum()),-v))
    threshold=-max(eligible)[1] if eligible else 1e99
    secondary=min(grid,key=lambda row:(abs(row[1]-len(gold)/2),row[0]))[0]
    meta.update(threshold=threshold,secondary_threshold=secondary,cheap_correct=int((cp==gold).sum()),rich_correct=rich,grid=grid)
    rows=[[i,int(g),int(c),int(r),float(m)] for i,g,c,r,m in zip(dv,gold,cp,rp,margin)]
    meta["dev_receipts_sha"]=write_rows(out/"dev.jsonl.gz.b64",rows)
    # Index hashes rather than verbose raw training index arrays in frozen manifest.
    meta["train_id_sha"]=hashlib.sha256(json.dumps(tr,separators=(",",":")).encode()).hexdigest()
    meta["dev_id_sha"]=hashlib.sha256(json.dumps(dv,separators=(",",":")).encode()).hexdigest()
    del meta["train_ids"],meta["dev_ids"]
    save_json(out/"frozen.json",meta)
def typo(text,index):
    count=0
    def replace(m):
        nonlocal count
        s=m.group();ordinal=count;count+=1
        if len(s)>=5 and int.from_bytes(h(f"53:{index}:{ordinal}"),"big")%5==0:
            return s[:1]+s[2]+s[1]+s[3:]
        return s
    return re.sub(r"[A-Za-z]+",replace,text)
def route(kind,xx,cw,rw,threshold,ids,budget=None):
    if kind=="cheap": return predict("cheap",xx,cw)[0],None
    if kind=="rich": return predict("rich",xx,rw)[0],None
    p,m=predict("cheap",xx,cw)
    if kind=="cascade": mask=m<threshold
    else:
        mask=np.zeros(len(xx),dtype=bool)
        chosen=sorted(range(len(xx)),key=lambda j:h(f"random53:{ids[j]}"))[:budget]
        mask[chosen]=True
    if mask.any():p[mask]=predict("rich",[x for x,yes in zip(xx,mask) if yes],rw)[0]
    return p,mask
def test(trainpath,out,testpath,secondary=False):
    assert sha(trainpath)==TRAIN_HASH
    x,y=dataset(trainpath);tr,dv,seen=split(x,y)
    meta=json.loads((out/"frozen.json").read_text());threshold=meta["secondary_threshold" if secondary else "threshold"]
    for k in ("cheap","rich"): assert sha(out/f"{k}.npz")==meta["fit"][k]["sha256"]
    cw,rw=(getweights(out,k) for k in ("cheap","rich"))
    tx,ty=dataset(testpath);assert len(tx)==7600
    ids=[i for i,t in enumerate(tx) if norm(t) not in seen]
    excluded=sorted(set(range(len(tx)))-set(ids))
    g=ty[ids]
    report={"test_sha":sha(testpath),"source_count":len(tx),"excluded_ids":excluded,"primary_count":len(ids),"mixes":{}}
    for mix in ("clean","typo"):
        xx=[tx[i] if mix=="clean" else typo(tx[i],i) for i in ids]
        cp,m=predict("cheap",xx,cw);rp,_=predict("rich",xx,rw)
        mask=m<threshold;budget=int(mask.sum())
        ca=np.where(mask,rp,cp)
        expected={"cheap":cp,"rich":rp,"cascade":ca}
        random_mask=np.zeros(len(ids),bool);random_mask[sorted(range(len(ids)),key=lambda j:h(f"random53:{ids[j]}"))[:budget]]=True
        expected["random"]=np.where(random_mask,rp,cp)
        timing={k:[] for k in expected}
        for repeat in range(3):
            kinds=list(expected);kinds=kinds[repeat:]+kinds[:repeat]
            for k in kinds:
                start=time.perf_counter();p,used=route(k,xx,cw,rw,threshold,ids,budget);timing[k].append(time.perf_counter()-start)
                assert np.array_equal(p,expected[k])
                if k in ("cascade","random"):assert np.array_equal(used,mask if k=="cascade" else random_mask)
        rows=[[i,int(gi),int(c),int(r),float(ma),bool(esc),bool(ran)] for i,gi,c,r,ma,esc,ran in zip(ids,g,cp,rp,m,mask,random_mask)]
        outmix={"rich_calls":budget,"receipt_sha":write_rows(out/f"{mix}.jsonl.gz.b64",rows),"policies":{}}
        for k,p in expected.items():
            outmix["policies"][k]={"correct":int((p==g).sum()),"correct_by_class":[int(((p==g)&(g==c)).sum()) for c in range(4)],"seconds":timing[k],"median_seconds":float(np.median(timing[k])),"rich_calls":len(ids) if k=="rich" else 0 if k=="cheap" else budget}
        # Full count for completeness, not included in primary timing.
        if excluded:
            ex=[tx[i] if mix=="clean" else typo(tx[i],i) for i in excluded]
            ep,em=predict("cheap",ex,cw);er,_=predict("rich",ex,rw)
            outmix["excluded_correct"]={"cheap":int((ep==ty[excluded]).sum()),"rich":int((er==ty[excluded]).sum()),"cascade":int((np.where(em<threshold,er,ep)==ty[excluded]).sum())}
        report["mixes"][mix]=outmix
    save_json(out/"metrics.json",report)
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["train","test"]);p.add_argument("train");p.add_argument("output");p.add_argument("--test");p.add_argument("--secondary",action="store_true")
    a=p.parse_args();out=Path(a.output);out.mkdir(exist_ok=True,parents=True)
    if a.mode=="train":train(a.train,out)
    else:test(a.train,out,a.test,a.secondary)
