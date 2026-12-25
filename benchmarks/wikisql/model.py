"""Restricted, typed WikiSQL query slots. No execution of source SQL."""
import hashlib,json,math,re,pickle,time
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from sklearn.linear_model import LogisticRegression
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.svm import LinearSVC
from sklearn.pipeline import make_pipeline

def canonical(x):return json.dumps(x,ensure_ascii=True,separators=(",",":"),sort_keys=True,allow_nan=False)
def sha(x):return hashlib.sha256(canonical(x).encode()).hexdigest()
def toks(s):return re.findall(r"[\w]+",str(s).casefold())
def text(s):return " ".join(str(s).casefold().split())
def stem(s):return s[:-1] if len(s)>3 and s.endswith("s") else s
def span(q,v):
    if not v:return -1
    return next((i for i in range(len(q)-len(v)+1) if q[i:i+len(v)]==v),-1)
def value(s,typ):
    if s is None:raise ValueError("null")
    if typ=="real":
        f=float(str(s).replace(",",""))
        if not math.isfinite(f):raise ValueError("nonfinite")
        return f
    if typ!="text":raise ValueError("type")
    return text(s)
def features(q,h):
    s=set(map(stem,q));v=set(map(stem,h));ov=len(s&v)
    pos=span(q,h)
    first=min((k for k,w in enumerate(q) if stem(w) in v),default=len(q))
    return [ov,ov/max(1,len(v)),ov/max(1,len(s)),float(pos>=0),1-first/max(1,len(q)),len(h)/10]
def parse(row):
    t=row["table"];types=t["types"];header=t["header"];q=toks(row["question"]);n=len(header)
    if not n or len(types)!=n or not t["rows"] or any(len(r)!=n for r in t["rows"]):raise ValueError("table")
    cells=[[value(s,typ) for s,typ in zip(r,types)] for r in t["rows"]]
    hs=[toks(h) for h in header]
    matches={}
    for raw,vals in zip(t["rows"],cells):
        for i,(s,v) in enumerate(zip(raw,vals)):
            vt=toks(s);p=span(q,vt)
            if p<0:continue
            key=(i,v);f=(len(vt),p,len(str(s)))
            if key not in matches or f>matches[key]:matches[key]=f
    candidates=[None]+sorted(matches,key=lambda k:(k[0],str(k[1])))
    cf=[[1,0,0,0,0,0,0,0,0,0,0,0]]
    for k in candidates[1:]:
        col,v=k;l,p,lchars=matches[k]
        cf.append([0,l,lchars/20,p/max(1,len(q)),float(types[col]=="real"),
                   *features(q,hs[col]),sum(r[col]==v for r in cells)/len(cells)])
    a=row["sql"];sel=a["sel"];agg=a["agg"];cc=a["conds"]
    ci,oi,cv=cc["column_index"],cc["operator_index"],cc["condition"]
    if not 0<=sel<n or agg not in range(6) or agg in (4,5) and types[sel]!="real":raise ValueError("gold")
    if len(ci)==0:goldc=0
    elif len(ci)==len(oi)==len(cv)==1 and oi[0]==0 and 0<=ci[0]<n:
        key=(ci[0],value(cv[0],types[ci[0]]))
        if key not in candidates:raise ValueError("ungrounded")
        goldc=candidates.index(key)
    else:raise ValueError("scope")
    return {"table":t["id"],"question":row["question"],"q":q,"hs":hs,"types":types,"rows":cells,
            "candidates":candidates,"cf":cf,"gold":[sel,agg,goldc]}

def selectfeatures(x,c):
    where=x["candidates"][c]
    return [[*features(x["q"],h),float(x["types"][i]=="real"),i/max(1,len(x["hs"])-1),
             float(where is not None and where[0]==i)] for i,h in enumerate(x["hs"])]
def read(path,limit):
    xs=[];tables=set();scan=0;eligible=0
    for batch in pq.ParquetFile(path).iter_batches(batch_size=512):
        for row in batch.to_pylist():
            i=scan;scan+=1;tables.add(row["table"]["id"])
            try:x=parse(row)
            except (ValueError,TypeError,IndexError,OverflowError):continue
            x["idx"]=i;xs.append(x);eligible+=1
            if eligible==limit:return xs,{"scanned":scan,"eligible":eligible,"tables":len(tables)},tables
    return xs,{"scanned":scan,"eligible":eligible,"tables":len(tables)},tables
def argmax(scores):
    a=np.asarray(scores);i=int(np.argmax(a))
    margin=float(a[i]-np.partition(a,-2)[-2]) if len(a)>1 else 100.
    return i,margin
def ruleagg(q):
    joined=" ".join(q)
    for op,words in [(3,("how many","number of","count of")),(5,("average","mean")),(4,("sum of","total of","total amount")),(1,("maximum","highest","largest","greatest","most")),(2,("minimum","lowest","smallest","least"))]:
        if any(span(q,toks(w))>=0 for w in words):return op
    return 0
def rulewhere(x):
    if len(x["cf"])==1:return 0
    return max(range(1,len(x["cf"])),key=lambda i:(x["cf"][i][1],x["cf"][i][6],x["cf"][i][2],-i))
def rulesel(x,c):
    f=selectfeatures(x,c)
    return max(range(len(f)),key=lambda i:(f[i][0]+f[i][1]+f[i][3]-1.5*f[i][-1],f[i][4],-i))
def predict_rule(x):
    c=rulewhere(x);return [rulesel(x,c),ruleagg(x["q"]),c]
def predict_learned(x,m,agg_scores):
    c,cm=argmax(m["where"].decision_function(x["cf"]))
    sf=selectfeatures(x,c);s,sm=argmax(m["select"].decision_function(sf))
    a,am=argmax(agg_scores)
    return [s,int(m["agg"].classes_[a]),c],min(cm,sm,am)
def outcome(queries,x):
    s,a,c=queries
    if not (type(s)is int and 0<=s<len(x["types"]) and type(a)is int and a in range(6)
            and type(c)is int and 0<=c<len(x["candidates"])):return None
    if a in (4,5) and x["types"][s]!="real":return None
    w=x["candidates"][c];vals=[r[s] for r in x["rows"] if w is None or r[w[0]]==w[1]]
    if a==0:out=vals
    elif a==1:out=[max(vals) if vals else None]
    elif a==2:out=[min(vals) if vals else None]
    elif a==3:out=[float(len(vals))]
    elif a==4:out=[sum(vals) if vals else None]
    else:out=[sum(vals)/len(vals) if vals else None]
    out=[round(float(v),9) if isinstance(v,(int,float)) else v for v in out]
    return sha(sorted(out,key=canonical))
def fit(train,dev):
    ts=time.perf_counter()
    wf=[];wy=[];sf=[];sy=[]
    for x in train:
        s,a,c=x["gold"]
        wf.extend(x["cf"]);wy.extend(int(i==c) for i in range(len(x["cf"])))
        f=selectfeatures(x,c);sf.extend(f);sy.extend(int(i==s) for i in range(len(f)))
    m={"where":LogisticRegression(max_iter=150,random_state=61).fit(wf,wy),
       "select":LogisticRegression(max_iter=150,random_state=61).fit(sf,sy),
       "agg":make_pipeline(TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=24000),LinearSVC(random_state=61)).fit([x["question"] for x in train],[x["gold"][1] for x in train])}
    fitsec=time.perf_counter()-ts
    scores=m["agg"].decision_function([x["question"] for x in dev])
    pred=[predict_learned(x,m,a) for x,a in zip(dev,scores)]
    grid=[]
    for threshold in (0,.25,.5,1,1.5,2,3,4):
        accepted=[(p,x) for (p,z),x in zip(pred,dev) if z>=threshold and outcome(p,x)is not None]
        correct=sum(p==x["gold"] for p,x in accepted)
        grid.append({"threshold":threshold,"accepted":len(accepted),"correct":correct})
    good=[r for r in grid if r["accepted"]>=.1*len(dev) and r["correct"]>=.9*r["accepted"]]
    gate=max(good,key=lambda r:(r["accepted"],-r["threshold"]))["threshold"] if good else None
    m["gate"]=gate
    return m,{"fit_seconds":fitsec,"grid":grid,"gate":gate,"train_count":len(train),"dev_count":len(dev)}
