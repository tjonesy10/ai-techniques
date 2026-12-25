"""X55: sparse premise/hypothesis evidence-specialist cascade."""
import argparse,hashlib,json,base64,gzip,re,time
from collections import defaultdict
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from scipy.sparse import hstack
from sklearn.feature_extraction import FeatureHasher
from sklearn.preprocessing import normalize
from sklearn.svm import LinearSVC
TRAIN="ef9a7b25d97390a62aeda7abe26aec8640600f50b818eaeb9107097d60ac6620"
DEV="00f5ed8deaed007fef3022f0215b287efbab815b1bb31ac3f3ff4f4129d41ffe"
KINDS=("hyp","cheap","rich")
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def h(s):return hashlib.sha256(s.encode()).digest()
def norm(s):return " ".join(s.casefold().split())
def load(p):
    t=pq.read_table(p);return list(zip(t["premise"].to_pylist(),t["hypothesis"].to_pylist(),t["label"].to_pylist()))
def pair(row):return norm(row[0]),norm(row[1])
def sample(rows,split,n,prior=set()):
    seen=set();prior=set(prior);ids=[]
    for c in range(3):
        picked=[]
        for i in sorted((i for i,r in enumerate(rows) if r[2]==c),key=lambda j:h(f"55:{split}:{j}")):
            key=pair(rows[i])
            if key in seen or key[0] in prior:continue
            seen.add(key);picked.append(i)
            if len(picked)==n:break
        assert len(picked)==n;ids+=picked
    return ids,{pair(rows[i])[0] for i in ids}
def test_ids(rows,prior):
    seen=set();ids=[];ex={"unknown":0,"prior_premise":0,"duplicate":0}
    for i,r in enumerate(rows):
        k=pair(r)
        if r[2] not in range(3):ex["unknown"]+=1;continue
        if k[0] in prior:ex["prior_premise"]+=1;continue
        if k in seen:ex["duplicate"]+=1;continue
        seen.add(k);ids.append(i)
    return ids,ex
def words(t):return re.findall(r"[\w]+",t.casefold())
def block(kind,rows):
    def lexical(role,t):
        w=words(t)
        return [role+":"+x for x in w]+[role+":"+a+" "+b for a,b in zip(w,w[1:])]
    def basic(r):
        return lexical("h",r[1])+(lexical("p",r[0]) if kind!="hyp" else [])
    def interaction(r):
        p=set(words(r[0]));q=set(words(r[1]));common=p&q
        fs=["s:"+w for w in sorted(common)]+["honly:"+w for w in sorted(q-p)]+["ponly:"+w for w in sorted(p-q)]
        fs += ["cross:"+a+"|"+b for a in sorted(p) for b in sorted(q)]
        fs+=["coverage:"+str(int(10*len(common)/max(1,len(q)))),"length:"+str(int(np.sign(len(words(r[1]))-len(words(r[0]))))),"negation:"+str(bool(p&{"no","not","never","nobody","nothing"})!=bool(q&{"no","not","never","nobody","nothing"}))]
        return fs
    x=normalize(FeatureHasher(n_features=2**16,input_type="string").transform(basic(r) for r in rows))
    if kind=="rich":x=hstack([x,normalize(FeatureHasher(n_features=2**18,input_type="string").transform(interaction(r) for r in rows))],format="csr")
    return x
def weights(out,k):
    with np.load(out/f"{k}.npz",allow_pickle=False) as a:return a["coef"],a["intercept"]
def predict(kind,rows,w):
    score=np.asarray(block(kind,rows)@w[0].T+w[1]);top=np.sort(score,axis=1)[:,-2:]
    return score.argmax(1),top[:,1]-top[:,0]
def jsonfile(p,v):p.write_text(json.dumps(v,indent=2)+"\n")
def rawrows(p,rows):
    data=b"".join((json.dumps(r,separators=(",",":"))+"\n").encode() for r in rows)
    p.write_bytes(base64.b64encode(gzip.compress(data,mtime=0)));return hashlib.sha256(data).hexdigest()
def idhash(ids):return hashlib.sha256(json.dumps(ids,separators=(",",":")).encode()).hexdigest()
def train(src,out):
    for k,v in (("train",TRAIN),("validation",DEV)):assert sha(src/f"{k}.parquet")==v
    tr=load(src/"train.parquet");dv=load(src/"validation.parquet")
    assert len(tr)==550152 and len(dv)==10000
    ti,pr=sample(tr,"train",8000);di,_=sample(dv,"validation",1000,pr)
    tr=[tr[i] for i in ti];dv=[dv[i] for i in di];g=np.array([r[2] for r in dv])
    m={"train_sha":TRAIN,"validation_sha":DEV,"train_ids_sha":idhash(ti),"validation_ids_sha":idhash(di),"fit":{}}
    pred={}
    for k in KINDS:
        start=time.perf_counter();model=LinearSVC(C=1,random_state=55,max_iter=5000).fit(block(k,tr),[r[2] for r in tr]);elapsed=time.perf_counter()-start
        assert model.n_iter_<5000 and list(model.classes_)==[0,1,2]
        path=out/f"{k}.npz";np.savez_compressed(path,coef=model.coef_,intercept=model.intercept_)
        pred[k],margin=predict(k,dv,weights(out,k))
        if k=="cheap":cm=margin
        m["fit"][k]={"seconds":elapsed,"bytes":path.stat().st_size,"sha":sha(path),"iterations":int(model.n_iter_),"dev_correct":int((pred[k]==g).sum())}
    m["dev_receipt_sha"]=rawrows(out/"dev.b64",[[i,int(y),int(a),int(b),int(c),float(z)] for i,y,a,b,c,z in zip(di,g,pred["hyp"],pred["cheap"],pred["rich"],cm)])
    jsonfile(out/"frozen.json",m)
def masks(ids,margin,k,budget):
    key=(lambda j:(margin[j],ids[j])) if k=="margin" else (lambda j:h(f"55:random:{ids[j]}"))
    mask=np.zeros(len(ids),bool);mask[sorted(range(len(ids)),key=key)[:budget]]=True;return mask
def test(src,out):
    m=json.loads((out/"frozen.json").read_text())
    tr=load(src/"train.parquet");dv=load(src/"validation.parquet");ti,pr=sample(tr,"train",8000);di,pd=sample(dv,"validation",1000,pr)
    assert idhash(ti)==m["train_ids_sha"] and idhash(di)==m["validation_ids_sha"]
    rows=load(src/"test.parquet");assert len(rows)==10000
    ids,ex=test_ids(rows,pr|pd);rows=[rows[i] for i in ids];g=np.array([r[2] for r in rows]);n=len(g)
    w={k:weights(out,k) for k in KINDS}
    for k in KINDS:assert sha(out/f"{k}.npz")==m["fit"][k]["sha"]
    pred={};marg=None
    for k in KINDS:
        pred[k],margin=predict(k,rows,w[k])
        if k=="cheap":marg=margin
    cp,rp=pred["cheap"],pred["rich"];mm={"hyp":np.zeros(n,bool),"cheap":np.zeros(n,bool),"rich":np.ones(n,bool)}
    for b in (25,50):
        for k in ("margin","random"):
            name=f"{k}-{b}";mm[name]=masks(ids,marg,k,n*b//100);pred[name]=np.where(mm[name],rp,cp)
    groups=defaultdict(list)
    for j,row in enumerate(rows):groups[norm(row[1])].append(j)
    contrast=[v for v in groups.values() if len(set(g[v]))>1]
    res={}
    for k,pp in pred.items():
        use=mm[k];res[k]={"correct":int((pp==g).sum()),"by_class":[int(((pp==g)&(g==y)).sum()) for y in range(3)],"rich_calls":int(use.sum()),"helpful":int((use&(cp!=g)&(rp==g)).sum()),"harmful":int((use&(cp==g)&(rp!=g)).sum()),"contrast_all_correct":sum(bool((pp[v]==g[v]).all()) for v in contrast),"contrast_correct":sum(int((pp[v]==g[v]).sum()) for v in contrast),"seconds":[]}
    names=list(pred)
    for t in range(3):
        for k in names[t:]+names[:t]:
            start=time.perf_counter()
            if k in KINDS:q,_=predict(k,rows,w[k])
            else:
                q,z=predict("cheap",rows,w["cheap"]);base,percent=k.split("-");use=masks(ids,z,base,n*int(percent)//100)
                q[use]=predict("rich",[r for r,yes in zip(rows,use) if yes],w["rich"])[0]
                assert np.array_equal(use,mm[k])
            res[k]["seconds"].append(time.perf_counter()-start);assert np.array_equal(q,pred[k])
    for a in res.values():a["median_seconds"]=float(np.median(a["seconds"]))
    digest=rawrows(out/"test.b64",[[i,int(y),int(a),int(b),int(c),float(z),sum(int(mm[k][j])<<u for u,k in enumerate(names))] for j,(i,y,a,b,c,z) in enumerate(zip(ids,g,pred["hyp"],cp,rp,marg))])
    jsonfile(out/"report.json",{"n":n,"test_sha":sha(src/"test.parquet"),"excluded":ex,"labels":[int((g==x).sum()) for x in range(3)],"contrast_groups":len(contrast),"contrast_rows":sum(map(len,contrast)),"routes":names,"receipt_sha":digest,"stats":res})
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("mode",choices=["train","test"]);p.add_argument("src",type=Path);p.add_argument("out",type=Path);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    (train if a.mode=="train" else test)(a.src,a.out)
