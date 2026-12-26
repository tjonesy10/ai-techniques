"""Gold-span MeasEval diagnostic. No raw data or predictions published."""
import csv, hashlib, io, json, math, pickle, re, resource, sys, time, zipfile
from collections import Counter, defaultdict
from pathlib import Path
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
import numpy as np

SHA = "c53b28506befad2edf6da7f9782c7711c6f955d34322425a60d3743f05d8fd57"
TYPES = {"MeasuredEntity", "MeasuredProperty", "Qualifier"}
ROOT = "MeasEval-1fa738b6bc9b72c84c88a80344ca3ab39a310a44/data/"
def docs(z, split):
    for path in sorted(z.namelist()):
        if not path.startswith(ROOT+split+"/tsv/") or not path.endswith(".tsv"):
            continue
        doc = Path(path).stem
        txt = z.read(path.replace("/tsv/", "/text/")[:-4]+".txt").decode("utf-8-sig")
        groups = defaultdict(list)
        for row in csv.DictReader(io.StringIO(z.read(path).decode("utf-8-sig")), delimiter="\t"):
            s,e = int(row["startOffset"]),int(row["endOffset"])
            span=(row["annotType"],s,e)
            if row["annotType"] not in TYPES|{"Quantity"} or not (0<=s<e<=len(txt)) or txt[s:e]!=row["text"]:
                yield doc,None,None,None
                break
            groups[row["annotSet"]].append(span)
        else:
            if any(sum(a[0]=="Quantity" for a in g)!=1 for g in groups.values()):
                yield doc,None,None,None
                continue
            gold=defaultdict(set)
            for g in groups.values():
                q=next(a for a in g if a[0]=="Quantity")
                gold[q].update(a for a in g if a[0] in TYPES)
            pool=sorted({a for g in groups.values() for a in g if a[0] in TYPES})
            yield doc,txt,gold,pool

def gap(q,c):
    return max(0,c[1]-q[2],q[1]-c[2])

def words(s):
    return set(re.findall(r"[a-z]+|[0-9]+",s.lower()))

def build(z, split):
    rows=[]; feats=[]; labels=[]; nearest=[]; articles=set(); excluded=[]; anchors=[]
    for doc,txt,gold,pool in docs(z,split):
        if txt is None:
            excluded.append(doc); continue
        article=doc.rsplit("-",1)[0]; articles.add(article)
        for q,targets in sorted(gold.items()):
            anchors.append((doc,*q))
            groups={typ:sorted([a for a in pool if a[0]==typ],key=lambda c:(gap(q,c),c[1],c[2])) for typ in TYPES}
            for typ in sorted(groups):
                for rank,c in enumerate(groups[typ]):
                    left,right=sorted([q,c],key=lambda a:(a[1],a[2]))
                    between=txt[left[2]:right[1]] if left[2]<right[1] else ""
                    f={"type="+typ:1,"log_gap":math.log1p(gap(q,c)),"log_rank":math.log1p(rank),
                       "before":int(c[2]<=q[1]),"after":int(c[1]>=q[2]),"overlap":int(gap(q,c)==0 and c[1]<q[2] and c[2]>q[1]),
                       "intervening_q":sum(left[2]<=other[1] and other[2]<=right[1] for other in gold if other!=q),
                       "periods":between.count("."),"semicolons":between.count(";"),"commas":between.count(","),"newlines":between.count("\n")}
                    for key,s in (("quant",txt[q[1]:q[2]]),("candidate",txt[c[1]:c[2]]),("between",between[:80]),("qnear",txt[max(0,q[1]-20):min(len(txt),q[2]+20)]),("cnear",txt[max(0,c[1]-20):min(len(txt),c[2]+20)])):
                        for w in words(s): f[key+"="+w]=1
                    rows.append((doc,q,c));feats.append(f);labels.append(c in targets);nearest.append(rank==0)
    return rows,feats,np.array(labels),np.array(nearest),articles,excluded,anchors

def stats(rows,gold,pred,anchors,mask):
    g=gold[mask];p=pred[mask];r=[row for row,keep in zip(rows,mask) if keep]
    tp=int(np.sum(g&p)); fp=int(np.sum(~g&p)); fn=int(np.sum(g&~p)); total=tp+fn
    bad={ (doc,*q) for (doc,q,c),x,y in zip(r,g,p) if x!=y }
    # Include anchors with no candidates in the all-anchors scope.
    return {"gold":total,"accepted":tp+fp,"tp":tp,"wrong":fp,"missed":fn,"precision":tp/(tp+fp) if tp+fp else None,"recall":tp/total if total else None,"f1":2*tp/(2*tp+fp+fn) if 2*tp+fp+fn else None,"anchors":len(anchors),"exact_anchors":len(anchors)-len(bad)}

def main():
    src=Path(sys.argv[1]); out=Path(sys.argv[2]); train_only="--train-only" in sys.argv
    assert hashlib.sha256(src.read_bytes()).hexdigest()==SHA
    with zipfile.ZipFile(src) as z:
        t0=time.perf_counter(); tr,tf,ty,tn,ta,tx,tan=build(z,"train"); t1=time.perf_counter()
        vec=DictVectorizer(); X=vec.fit_transform(tf)
        model=LogisticRegression(C=1,max_iter=500,solver="liblinear",random_state=17).fit(X,ty)
        t2=time.perf_counter()
        if train_only:
            print(len(tr),int(ty.sum()),len(tan),len(tx),model.n_iter_);return
        rows,features,gold,near,ea,ex,an=build(z,"eval"); t3=time.perf_counter()
        Xeval=vec.transform(features); prob=model.predict_proba(Xeval)[:,1]; t4=time.perf_counter()
    unseen=np.array([row[0].rsplit("-",1)[0] not in ta for row in rows])
    unseen_an=[a for a in an if a[0].rsplit("-",1)[0] not in ta]
    all_mask=np.ones(len(rows),dtype=bool)
    policies={"all":all_mask,"nearest":near,"logistic_05":prob>=.5,"logistic_09":prob>=.9}
    results={}
    for name,p in policies.items():
        results[name]={"all":stats(rows,gold,p,an,all_mask),"nonoverlap":stats(rows,gold,p,unseen_an,unseen),
                       "by_type":{typ:stats(rows,gold,p,sorted({(doc,*q) for doc,q,c in rows if c[0]==typ}),np.array([c[0]==typ for _,_,c in rows])) for typ in sorted(TYPES)}}
    # Local-only prediction receipt, no text or group IDs; gold flags local only.
    receipts={"rows":[[doc,list(q),list(c),bool(g),bool(n),float(p)] for (doc,q,c),g,n,p in zip(rows,gold,near,prob)],"anchors":an,"excluded":ex}
    raw=json.dumps(receipts,sort_keys=True,separators=(",",":")).encode()
    out.write_bytes(raw)
    a=results["logistic_05"]["all"];b=results["nearest"]["all"];h=results["logistic_09"]["all"]
    data={"train_pairs":len(tr),"train_gold":int(ty.sum()),"train_anchors":len(tan),"train_excluded_docs":len(tx),"eval_pairs":len(rows),"eval_excluded_docs":len(ex),"train_articles":len(ta),"eval_articles":len(ea),"shared_articles":len(ta&ea),"model_bytes":len(pickle.dumps((vec,model))),"iterations":int(model.n_iter_[0]),"results":results,"receipt_sha256":hashlib.sha256(raw).hexdigest(),
          "gates":{"support":a["gold"]>=100,"f1_gain":a["f1"]-b["f1"]>=.05,"precision":h["precision"] is not None and h["precision"]>=.95,"recall":h["recall"]>=.5},
          "timing_seconds":{"train_features":t1-t0,"train_fit":t2-t1,"eval_features":t3-t2,"eval_scoring":t4-t3},"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
    print(json.dumps(data,indent=2,sort_keys=True))

if __name__=="__main__":main()
