"""X63: source scope prediction without source SQL in features."""
import model as m
import json,pickle,hashlib,time,re,sys
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.sparse import hstack,csr_matrix
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression

DUMMY={"sel":0,"agg":0,"conds":{"column_index":[],"operator_index":[],"condition":[]}}
COMP=("greater than","less than","more than","fewer than","at least","at most","above","below","before","after","over","under","between","not equal")
def input_only(question,table):
    try:
        x=m.parse({"question":question,"table":table,"sql":DUMMY})
        del x["gold"]
        return x
    except (ValueError,TypeError,IndexError,OverflowError): return None
def label(row,x):
    if x is None:return "table",None
    sql=row["sql"]; cc=sql["conds"]
    if len(cc["column_index"])>1:return "multi",None
    if any(o!=0 for o in cc["operator_index"]):return "inequality",None
    try:return "supported",m.parse(row)["gold"]
    except (ValueError,TypeError,IndexError,OverflowError) as e:return str(e),None
def num(x):
    if x is None:return [0.]*14
    q=x["q"]; cf=x["cf"][1:]
    spans=[(round(f[3]*max(1,len(q))),int(f[1])) for f in cf]
    # greedily count nonoverlapping matching spans; overlapping values often refer to same entity
    end=-1; dis=0
    for p,l in sorted(set(spans),key=lambda z:(z[0]+z[1],z[0])):
        if p>=end:dis+=1;end=p+l
    comp=sum(m.span(q,m.toks(w))>=0 for w in COMP)
    return [len(q),len(x["hs"]),len(x["rows"]),len(cf),len(set(k[0] for k in x["candidates"][1:])),
            max((f[1] for f in cf),default=0),max((f[6] for f in cf),default=0),dis,comp,
            q.count("and"),q.count("or"),sum(w.isdigit() for w in q),
            sum(t=="real" for t in x["types"]),max((f[3] for f in cf),default=0)]
def dataset(path,limit=None,start=0,exclude=()):
    xs=[];tables=set();seen=set(exclude);old=set();overlap=0;scan=0
    for batch in m.pq.ParquetFile(path).iter_batches(batch_size=512):
        for row in batch.to_pylist():
            i=scan;scan+=1;t=row["table"]["id"];tables.add(t)
            if i<start:old.add(t);continue
            if i>=limit if limit is not None else False:return xs,tables,{"scanned":i,"prior_tables":len(old),"overlap":overlap}
            if t in old or t in seen:overlap+=1;continue
            x=input_only(row["question"],row["table"]);reason,gold=label(row,x)
            xs.append((i,t,row["question"],x,reason,gold,num(x)))
    return xs,tables,{"scanned":scan,"prior_tables":len(old),"overlap":overlap}
def design(a,v,s,fit=False):
    text=[r[2] for r in a];nums=np.array([r[6] for r in a])
    t=v.fit_transform(text) if fit else v.transform(text)
    n=s.fit_transform(nums) if fit else s.transform(nums)
    return t,hstack([t,csr_matrix(n)],format="csr")
def gate(scores,labels,grid):
    allrows=[]
    for t in grid:
        decisions=[v is not None and v>=t for v in scores]
        kn=sum(y for y in labels);un=len(labels)-kn
        cov=sum(d and y for d,y in zip(decisions,labels))/max(1,kn)
        rej=sum(not d and not y for d,y in zip(decisions,labels))/max(1,un)
        allrows.append([t,cov,rej])
    feasible=[r for r in allrows if r[1]>=.6 and r[2]>=.9]
    enough=[r for r in allrows if r[1]>=.6]
    chosen=max(feasible,key=lambda r:(r[1],r[2],r[0])) if feasible else max(enough,key=lambda r:(r[2],r[1],r[0])) if enough else max(allrows,key=lambda r:(r[1],r[2],r[0]))
    return chosen,allrows,bool(feasible)
def scores(a,b):
    t,h=design(a,b["v"],b["s"])
    pp=b["text"].predict_proba(t)[:,1];hh=b["hybrid"].predict_proba(h)[:,1]
    ag=b["query"]["agg"].decision_function([r[2] for r in a])
    out=[]
    for i,r in enumerate(a):
        x=r[3]
        if x is None:out.append((None,None,None,None,None));continue
        p,z=m.predict_learned(x,b["query"],ag[i])
        if m.outcome(p,x) is None:z=None
        out.append((float(pp[i]),float(hh[i]),z,p,bool(r[6][7]<=1 and r[6][8]==0)))
    return out
def read_tables(path):
    return {r["table"]["id"] for batch in m.pq.ParquetFile(path).iter_batches(columns=["table"],batch_size=512) for r in batch.to_pylist()}
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def train():
    start=time.perf_counter();tr,_,_=dataset("train.parquet",12000);dv,_,_=dataset("validation.parquet",3000)
    b={"v":TfidfVectorizer(ngram_range=(1,2),min_df=2,max_features=24000),"s":StandardScaler()}
    a,h=design(tr,b["v"],b["s"],True);y=[r[4]=="supported" for r in tr]
    for key,x in [("text",a),("hybrid",h)]:b[key]=LogisticRegression(max_iter=200,random_state=63).fit(x,y)
    trainq,_,_=m.read("train.parquet",9000);devq,_,_=m.read("validation.parquet",1500)
    b["query"],_=m.fit(trainq,devq)
    sc=scores(dv,b);labels=[r[4]=="supported" for r in dv];cal={}
    for i,key in enumerate(("text","hybrid","margin")):
        grid=[j/40 for j in range(41)] if i<2 else [0,.25,.5,1,1.5,2,3,4,1000]
        c,rows,passed=gate([r[i] for r in sc],labels,grid);cal[key]={"chosen":c,"grid":rows,"feasible":passed}
    b["thresholds"]={k:v["chosen"][0] for k,v in cal.items()}
    Path("frozen.pkl").write_bytes(pickle.dumps(b,protocol=5))
    report={"train":dict(Counter(r[4] for r in tr)),"dev":dict(Counter(r[4] for r in dv)),"calibration":cal,"thresholds":b["thresholds"],"model_sha":digest("frozen.pkl"),"model_bytes":Path("frozen.pkl").stat().st_size,"train_sha":digest("train.parquet"),"dev_sha":digest("validation.parquet"),"fit_calibration_seconds":time.perf_counter()-start}
    Path("calibration.json").write_text(json.dumps(report,indent=2));print(json.dumps({k:v for k,v in report.items() if k!="calibration"}))
def evaluate():
    start=time.perf_counter()
    cal=json.loads(Path("calibration.json").read_text());assert digest("frozen.pkl")==cal["model_sha"]
    b=pickle.loads(Path("frozen.pkl").read_bytes());exclude=read_tables("train.parquet")|read_tables("validation.parquet")
    a,_,meta=dataset("test.parquet",start=11278,exclude=exclude)
    prep=time.perf_counter()-start;t=time.perf_counter();sc=scores(a,b);prediction=time.perf_counter()-t
    rows=[]
    for r,s in zip(a,sc):
        idx,table,_,x,reason,gold,_=r;pt,ph,z,p,rule=s
        dec=[x is not None,bool(rule)]+[v is not None and v>=b["thresholds"][k] for k,v in zip(("text","hybrid","margin"),s[:3])]
        rows.append({"idx":idx,"table":m.sha(table),"reason":reason,"gold":gold,"proposal":p,"scores":[pt,ph,z],"rule":rule,"decisions":dec,"valid":x is not None and m.outcome(p,x)is not None})
    report={"meta":meta,"tables":len(set(r[1] for r in a)),"test_sha":digest("test.parquet"),"model_sha":cal["model_sha"],"prep_seconds":prep,"predict_seconds":prediction,"policies":["always","rule","text","hybrid","margin"],"rows":rows}
    Path("report.json").write_text(m.canonical(report));print(meta,"rows",len(rows),Counter(r["reason"] for r in rows))
if __name__=="__main__": {"train":train,"evaluate":evaluate}[sys.argv[1]]()
