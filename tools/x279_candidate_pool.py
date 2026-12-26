"""Affordable WikiSQL candidate recall at matched pool sizes."""
import argparse,hashlib,json,pickle,time
from pathlib import Path
import numpy as np
import pyarrow.parquet as pq
from benchmarks.wikisql import model as m
from tools.x278_wikisql_probe import proposals,valid

PINS={"train":"f63bcb4475a01edc50c74f043adcb6e50e87bf07fcbeacd3f5d896e10fcae19b",
      "validation":"5570a066e243654b43f1d3725840cef69a9951a8c0ed6aedae8929df4a4110c4",
      "test":"a42db7189c6923d3c423051845df54502bb85f2af82c14c95cdbc18c80969a7e"}
KS=(1,3,5,10)

def check(source):
    for name,sha in PINS.items():
        with (source/(name+".parquet")).open("rb") as f:assert hashlib.file_digest(f,"sha256").hexdigest()==sha

def fit(source,out):
    check(source)
    start=time.process_time();train,tm,ti=m.read(source/"train.parquet",9000);dev,dm,di=m.read(source/"validation.parquet",1500)
    assert len(train)==9000 and len(dev)==1500 and not ti&di
    model,meta=m.fit(train,dev);b=pickle.dumps(model,protocol=5)
    (out/"model.pkl").write_bytes(b)
    receipt={"sha":hashlib.sha256(b).hexdigest(),"bytes":len(b),"meta":meta,"train":tm,"validation":dm,"cpu_s":time.process_time()-start}
    (out/"fit.json").write_text(json.dumps(receipt,indent=2)+"\n")

def select(source,limit=300,minimum=200,salt="x279-candidate-census-v1:"):
    strata={0:[],1:[]};counts={"total":0,"outside_scope":0,"eligible":0};idx=-1
    for batch in pq.ParquetFile(source/"test.parquet").iter_batches(batch_size=512):
        for row in batch.to_pylist():
            idx+=1;counts["total"]+=1
            try:x=m.parse(row)
            except (ValueError,TypeError,IndexError,OverflowError):counts["outside_scope"]+=1;continue
            counts["eligible"]+=1;strata[int(x["gold"][2]!=0)].append((hashlib.sha256((salt+str(idx)).encode()).hexdigest(),idx,x["table"]))
    selected=[];used=set();balance=[]
    for st in (0,1):
        n=0
        for _,idx,table in sorted(strata[st]):
            if table in used:continue
            used.add(table);selected.append(idx);n+=1
            if n==limit:break
        balance.append(n)
    assert min(balance)>=minimum
    for name in ("train","validation"):
        for b in pq.ParquetFile(source/(name+".parquet")).iter_batches(batch_size=512,columns=["table.id"]):
            assert not used&{r["table"]["id"] for r in b.to_pylist()}
    return selected,counts,balance

def rankings(score):return sorted(range(len(score)),key=lambda i:(-score[i],i))

def rank_tuples(x,wr,ar,sr):
    a=[]
    for wc,c in enumerate(wr):
        for sc,s in enumerate(sr[c]):
            for ac,agg in enumerate(ar):
                q=[s,agg,c]
                if valid(x,q):a.append((wc+sc+ac,wc,sc,ac,q))
    return [v[-1] for v in sorted(a)]

def lexical(x):
    base,first=proposals(x)
    wr=sorted(range(1,len(x["cf"])),key=lambda i:(x["cf"][i][1],x["cf"][i][6],x["cf"][i][2],-i),reverse=True)+[0]
    ag=m.ruleagg(x["q"]); ar=[ag]+[a for a in (0,3,1,2,4,5) if a!=ag]
    sr={}
    for c in wr:
        f=m.selectfeatures(x,c)
        sr[c]=sorted(range(len(f)),key=lambda i:(f[i][0]+f[i][1]+f[i][3]-1.5*f[i][-1],f[i][4],-i),reverse=True)
    order=rank_tuples(x,wr,ar,sr)
    return (first+[q for q in order if q not in first])[:10]

def learned(x,model):
    wr=rankings(model["where"].decision_function(x["cf"]))
    scores=model["agg"].decision_function([x["question"]])[0]
    ar=[int(model["agg"].classes_[i]) for i in rankings(scores)]
    sr={c:rankings(model["select"].decision_function(m.selectfeatures(x,c))) for c in wr}
    return rank_tuples(x,wr,ar,sr)[:10]

def hybrid(a,b):
    result=[]
    for i in range(max(len(a),len(b))):
        for pool in (a,b):
            if i<len(pool) and pool[i] not in result:result.append(pool[i])
    return result[:10]

def evaluate(source,out,limit=300,minimum=200,salt="x279-candidate-census-v1:",expected_model_sha=None):
    check(source);receipt=json.loads((out/"fit.json").read_text());b=(out/"model.pkl").read_bytes();assert hashlib.sha256(b).hexdigest()==receipt["sha"]
    if expected_model_sha is not None:assert receipt["sha"]==expected_model_sha
    model=pickle.loads(b) # self-generated artifact checked above
    ts=time.process_time();ids,counts,balance=select(source,limit,minimum,salt);wanted=set(ids);idx=-1;allrows={}
    for batch in pq.ParquetFile(source/"test.parquet").iter_batches(batch_size=512):
        for raw in batch.to_pylist():
            idx+=1
            if idx in wanted:allrows[idx]=m.parse(raw)
    prep=time.process_time()-ts
    rows=[];timings={p:0. for p in ("lexical","learned","hybrid")};summary={}
    for idx in ids:
        x=allrows[idx];g=x["gold"];y={k:v for k,v in x.items() if k!="gold"}
        t=time.process_time();lex=lexical(y);timings["lexical"]+=time.process_time()-t
        t=time.process_time();lrn=learned(y,model);timings["learned"]+=time.process_time()-t
        t=time.process_time();mix=hybrid(lrn,lex);timings["hybrid"]+=time.process_time()-t
        pools={"lexical":lex,"learned":lrn,"hybrid":mix};st=int(g[2]!=0)
        for name,pool in pools.items():
            assert len(set(map(tuple,pool)))==len(pool) and all(valid(y,q) for q in pool)
            for k in KS:
                s=summary.setdefault(name+"/"+str(st)+"/"+str(k),{"total":0,"covered":0,"candidates":0})
                s["total"]+=1;s["covered"]+=g in pool[:k];s["candidates"]+=len(pool[:k])
        rows.append({"idx":idx,"table_hash":m.sha(x["table"]),"gold":g,"pools":pools})
    totals={}
    for name in timings:
        totals[name]={str(k):sum(summary[name+"/"+str(st)+"/"+str(k)]["covered"] for st in (0,1)) for k in KS}
    n=len(rows);gate={name:totals[name]["3"]>=.8*n and totals[name]["3"]-totals["lexical"]["3"]>=.1*n for name in ("learned","hybrid")}
    report={"fit":receipt,"selection_config":{"limit":limit,"minimum":minimum,"salt":salt},"selection":ids,"source_counts":counts,"balance":balance,"summary":summary,"totals":totals,"gate":gate,
            "setup_cpu_s":prep,"ranking_cpu_s":timings,"rows":rows}
    (out/"report.json").write_text(json.dumps(report,separators=(",",":"))+"\n")
    print(json.dumps({k:v for k,v in report.items() if k not in ("rows","selection")},indent=2),flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument("phase",choices=["fit","evaluate"]);p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);p.add_argument("--limit",type=int,default=300);p.add_argument("--minimum",type=int,default=200);p.add_argument("--salt",default="x279-candidate-census-v1:");p.add_argument("--expected-model-sha");a=p.parse_args()
    assert 0<a.minimum<=a.limit
    a.output.mkdir(parents=True,exist_ok=True)
    if a.phase=="fit":fit(a.source,a.output)
    else:evaluate(a.source,a.output,a.limit,a.minimum,a.salt,a.expected_model_sha)

if __name__=="__main__":main()
