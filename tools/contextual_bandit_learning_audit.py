"""Independent X81 source, feedback and routing audit."""
import hashlib,json,sys,random,copy,statistics
from pathlib import Path
from collections import defaultdict
import numpy as np
from sklearn.datasets import load_digits
MIX=("clean","mask");SEEDS=range(410,418)
def sha(bs):return hashlib.sha256(bs).hexdigest()
def jd(x):return sha(json.dumps(x,separators=(",",":")).encode())
def source():
    data=load_digits();x=np.asarray(data.images,dtype=np.uint8);y=np.asarray(data.target,dtype=np.uint8)
    order=sorted(range(len(x)),key=lambda i:sha(f"x81:row:{i}".encode()))
    groups=[];previous=set()
    for group in (order[:900],order[900:1350],order[1350:]):
        ids=[i for i in group if x[i].tobytes() not in previous];groups.append(ids)
        previous.update(x[i].tobytes() for i in ids)
    return x,y,groups,sha(x.tobytes()+y.tobytes())
def pix(x,i,m):
    z=x[i].astype(float)
    if m=="mask":
        hx=bytes.fromhex(sha(f"x81:mask:{i}".encode()))
        for a in (hx[0]%7,hx[0]%7+1):
            for b in (hx[1]%7,hx[1]%7+1):z[a,b]=0.
    return z
def down(z):return np.array([z[i:i+2,j:j+2].sum() for i in range(0,8,2) for j in range(0,8,2)])
def ref_scores(x,y,ids,fit,m,centroids):
    flat=x[fit].reshape(len(fit),64).astype(float);labels=y[fit];idx=np.array(fit)
    norms=np.einsum("ij,ij->i",flat,flat)
    records=[]
    for i in ids:
        z=pix(x,i,m);c=down(z);dist=np.array([np.sum((c-w)**2) for w in centroids])
        rank=sorted(range(10),key=lambda a:(dist[a],a));margin=float(dist[rank[1]]-dist[rank[0]])
        v=z.ravel();d=norms+np.dot(v,v)-2*(flat@v)
        nearest=np.lexsort((idx,d))[:3];labels3=labels[nearest]
        rich=min(range(10),key=lambda a:(-sum(labels3==a),a))
        records.append([i,int(y[i]),rank[0],rich,margin])
    return records
def binno(x,cuts):return sum(x>=c for c in cuts)
def trace(rows,cuts,method,seed):
    rng=random.Random(seed);counts=[[2,2] for _ in range(4)];succ=[[1,1] for _ in range(4)]
    quota=len(rows)//2;log=[];rich=0
    for k,(i,g,c,r,m) in enumerate(rows):
        b=binno(m,cuts)
        if method=="full":
            actions=(0,1)
        else:
            rem=len(rows)-k
            if method=="uniform":p=quota/rem
            elif quota==0:p=0.
            elif quota==rem:p=1.
            else:p=.85 if succ[b][1]*counts[b][0]>succ[b][0]*counts[b][1] else .15
            a=int(rng.random()<p);quota-=a;rich+=a
            actions=(a,)
        for a in actions:
            correct=int((c,r)[a]==g);counts[b][a]+=1;succ[b][a]+=correct
            if method!="full":log.append([i,b,a,correct,p])
    if method!="full":assert rich==len(rows)//2 and quota==0
    gain=[succ[b][1]/counts[b][1]-succ[b][0]/counts[b][0] for b in range(4)]
    return dict(gains=gain,counts=counts,success=succ,log_sha=jd(log),reward=sum(l[3] for l in log),rich=rich,feedback=len(rows)*(2 if method=="full" else 1)),log
def check_train(actual,expected):assert actual==expected
def selected(rows,b,cuts,gain,method,seed):
    a=[]
    for i,g,c,r,m in rows:
        if method=="random":key=sha(f"x81:random:{seed}:{i}".encode())
        elif method in ("margin","cheap","rich"):key=(m,i)
        elif method=="oracle":key=((c==g)-(r==g),i)
        else:key=(-gain[binno(m,cuts)],m,i)
        a.append((key,i))
    a.sort();chosen={i for _,i in a[:b]}
    return dict(rich=len(chosen),correct=sum((r if i in chosen else c)==g for i,g,c,r,m in rows),selection_sha=jd(sorted(chosen)))
def key(r):return (r["mix"],r["method"],r["seed"],r["budget"])
def validate_keys(rows,n):
    expected=set()
    for m in MIX:
        expected|={(m,"cheap",0,0),(m,"rich",0,n)}
        for b in (n//4,n//2):
            expected|={(m,k,0,b) for k in ("margin","oracle","full")}
            expected|={(m,k,s,b) for k in ("random","uniform","adaptive") for s in SEEDS}
    assert len(rows)==len(expected) and {key(r) for r in rows}==expected
def check_route(actual,expected):assert all(actual[j]==v for j,v in expected.items())
def compare_rows(rows,ref):
    assert len(rows)==len(ref)
    for a,b in zip(rows,ref):
        assert a[:4]==b[:4] and abs(a[4]-b[4])<1e-9
def audit(frozen,report):
    x,y,groups,digest=source();fit,train,test=groups
    assert digest==frozen["dataset_sha"] and groups==[frozen[k] for k in ("fit_ids","learn_ids","test_ids")]
    centroids=np.array([np.mean(np.stack([down(x[i].astype(float)) for i in fit if y[i]==c]),axis=0) for c in range(10)])
    assert np.array_equal(centroids,np.array(frozen["centroids"]))
    validate_keys(report["results"],len(test))
    ag=defaultdict(list);last=None;feedback=0
    for m in MIX:
        train_rows=ref_scores(x,y,train,fit,m,centroids)
        test_rows=ref_scores(x,y,test,fit,m,centroids)
        f=frozen["fits"][m]
        # Candidate margin distances are computed with NumPy sum same ordering;
        # independent per-row distance implementation should produce identical serialized rows.
        assert jd(train_rows)==f["row_sha"]
        compare_rows(report["rows"][m],test_rows)
        cut=sorted(r[4] for r in train_rows);assert f["cuts"]==[cut[len(cut)*k//4] for k in (1,2,3)]
        e,_=trace(train_rows,f["cuts"],"full",0);check_train(f["full"],e)
        for method in ("uniform","adaptive"):
            for seed in SEEDS:
                e,log=trace(train_rows,f["cuts"],method,seed);check_train(f[method][str(seed)],e);feedback+=len(log);last=(e,log)
        for r in report["results"]:
            if r["mix"]!=m:continue
            k=r["method"];seed=r["seed"]
            gain=f[k][str(seed)]["gains"] if k in ("uniform","adaptive") else f["full"]["gains"] if k=="full" else None
            e=selected(test_rows,r["budget"],f["cuts"],gain,k,seed)
            check_route(r,e)
            ag[m,k,r["budget"]].append(r["correct"])
    out={}
    for (m,k,b),v in ag.items():out.setdefault(m,{}).setdefault(str(b),{})[k]={"mean_correct":statistics.mean(v),"min":min(v),"max":max(v),"n":len(v)}
    controls=[]
    def reject(name,fun):
        try:fun()
        except AssertionError:controls.append(name)
        else:raise AssertionError("accepted "+name)
    def eq(a,b):assert a==b
    reject("source_identity",lambda:eq(digest,"0"*64))
    e,log=last
    for name,j in (("chosen_reward",3),("propensity",4)):
        bad=copy.deepcopy(log);bad[0][j]=1-bad[0][j]
        reject(name,lambda:eq(jd(bad),e["log_sha"]))
    reject("quota",lambda:check_train(dict(e,rich=e["rich"]+1),e))
    rows=report["rows"]["mask"];bad=copy.deepcopy(rows);bad[0][2]=(bad[0][2]+1)%10
    reject("prediction",lambda:compare_rows(bad,rows))
    r=report["results"][-1];k=r["method"];p=frozen["fits"][r["mix"]];gain=p[k][str(r["seed"])]["gains"];expected=selected(report["rows"][r["mix"]],r["budget"],p["cuts"],gain,k,r["seed"])
    reject("rank_budget",lambda:check_route(dict(r,rich=r["rich"]+1),expected))
    reject("missing_row",lambda:validate_keys(report["results"][:-1],len(test)))
    return dict(dataset_sha=digest,sizes=[len(g) for g in groups],feedback=feedback,full_feedback=4*len(train),policy_rows=len(report["results"]),test_predictions=2*len(test),controls=controls,aggregates=out)
if __name__=="__main__":
    f=json.loads(Path(sys.argv[1]).read_text());r=json.loads(Path(sys.argv[2]).read_text());o=audit(f,r)
    Path(sys.argv[3]).write_text(json.dumps(o,sort_keys=True,indent=2)+"\n");print(o["sizes"],o["feedback"],o["policy_rows"],o["controls"])
