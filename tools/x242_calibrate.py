"""Selective gold-span links and complete-set diagnostics on fresh trial paragraphs."""
import hashlib,json,pickle,resource,sys,time,zipfile
from pathlib import Path
from collections import defaultdict
import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from tools.x241_scope import build,SHA,ROOT,stats

GRID=[i/100 for i in range(50,100,5)]+[.99]
def article(doc):return doc.rsplit("-",1)[0]
def articles(z,split):
    return {article(Path(n).stem) for n in z.namelist() if n.startswith(ROOT+split+"/tsv/") and n.endswith(".tsv")}
def choose(gold, scores, min_accepted):
    info=[]
    for t in GRID:
        pick=scores>=t; n=int(pick.sum()); k=int((pick&gold).sum())
        info.append({"threshold":t,"accepted":n,"correct":k,"precision":k/n if n else None})
    valid=[x for x in info if x["accepted"]>=min_accepted and x["precision"]>=.95]
    return max(valid,key=lambda x:(x["correct"],x["threshold"]))["threshold"] if valid else 2.,info
def sets(rows, labels, prob, anchors):
    indices=defaultdict(list)
    for i,(d,q,c) in enumerate(rows):indices[(d,*q)].append(i)
    correct=[]; confidence=[]
    for a in anchors:
        ids=indices[a]; p=prob[ids]
        correct.append(bool(np.all((p>=.5)==labels[ids])))
        confidence.append(float(np.min(np.maximum(p,1-p))) if ids else 1.)
    return np.array(correct),np.array(confidence)
def set_stats(correct,confidence,t):
    accept=confidence>=t;n=int(accept.sum());k=int((accept&correct).sum())
    return {"accepted":n,"correct":k,"wrong":n-k,"abstained":len(correct)-n,"coverage":n/len(correct),"precision":k/n if n else None}
class TrialPathAdapter:
    def __init__(self,z): self.z=z
    def namelist(self): return self.z.namelist()
    def read(self,name): return self.z.read(name.replace('/data/trial/text/','/data/trial/txt/'))

def main():
    src=Path(sys.argv[1]);out=Path(sys.argv[2]);assert hashlib.sha256(src.read_bytes()).hexdigest()==SHA
    t0=time.perf_counter()
    with zipfile.ZipFile(src) as z:
        train_articles=articles(z,"train")-articles(z,"trial")
        ca=set(sorted(train_articles,key=lambda x:hashlib.sha256(x.encode()).hexdigest())[:len(train_articles)//4]);fit=train_articles-ca
        tr,tf,ty,tn,ta,tx,tan=build(z,"train")
        ft=[i for i,(d,q,c) in enumerate(tr) if article(d) in fit]
        ct=[i for i,(d,q,c) in enumerate(tr) if article(d) in ca]
        vec=DictVectorizer(); X=vec.fit_transform([tf[i] for i in ft])
        model=LogisticRegression(C=1,max_iter=500,solver="liblinear",random_state=17).fit(X,ty[ft])
        cp=model.predict_proba(vec.transform([tf[i] for i in ct]))[:,1]
        cr=[tr[i] for i in ct];cg=ty[ct];can=[a for a in tan if article(a[0]) in ca]
        pair_t,pair_cal=choose(cg,cp,30); sc,cf=sets(cr,cg,cp,can);set_t,set_cal=choose(sc,cf,20)
        t1=time.perf_counter()
        # Trial contents are not opened until fit and calibration complete.
        rows,feat,gold,near,ea,ex,an=build(TrialPathAdapter(z),"trial")
        assert not ea&fit and not ea&ca and not fit&ca
        prob=model.predict_proba(vec.transform(feat))[:,1]
    t2=time.perf_counter()
    mask=np.ones(len(rows),dtype=bool); ec,ef=sets(rows,gold,prob,an)
    pairs={name:stats(rows,gold,pred,an,mask) for name,pred in (("nearest",near),("fixed_05",prob>=.5),("fixed_09",prob>=.9),("calibrated",prob>=pair_t))}
    set_results={name:set_stats(ec,ef,t) for name,t in (("fixed_05",.5),("fixed_09",.9),("calibrated",set_t))}
    receipt={"rows":[[d,list(q),list(c),bool(g),bool(n),float(p)] for (d,q,c),g,n,p in zip(rows,gold,near,prob)],"anchors":an,"excluded":ex,"pair_threshold":pair_t,"set_threshold":set_t,"fit_articles":sorted(fit),"cal_articles":sorted(ca)}
    raw=json.dumps(receipt,sort_keys=True,separators=(",",":")).encode();out.write_bytes(raw)
    pp=pairs["calibrated"];ss=set_results["calibrated"]
    print(json.dumps({"fit_articles":len(fit),"cal_articles":len(ca),"trial_articles":len(ea),"overlap":len((fit|ca)&ea),"train_pairs":len(ft),"cal_pairs":len(ct),"cal_anchors":len(can),"trial_pairs":len(rows),"trial_anchors":len(an),"trial_excluded_docs":len(ex),"pair_threshold":pair_t,"set_threshold":set_t,"pair_cal":pair_cal,"set_cal":set_cal,"pairs":pairs,"sets":set_results,"model_bytes":len(pickle.dumps((vec,model))),"timing_seconds":{"fit_and_cal":t1-t0,"trial":t2-t1},"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,"receipt_sha256":hashlib.sha256(raw).hexdigest(),"gates":{"support":pp["gold"]>=100,"pair_precision":pp["precision"] is not None and pp["precision"]>=.95,"pair_recall":pp["recall"]>=.5,"set_precision":ss["precision"] is not None and ss["precision"]>=.95,"set_coverage":ss["coverage"]>=.2}},indent=2,sort_keys=True))
if __name__=="__main__":main()
