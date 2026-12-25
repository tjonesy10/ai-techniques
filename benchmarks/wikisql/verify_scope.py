"""Independent policy replay, source label and typed SQL checks."""
import copy,json,pickle,sqlite3,time
from pathlib import Path
from collections import Counter
import model as m
import scope as s
import numpy as np

def source_label(raw,x):
    sql=raw["sql"]; cond=sql["conds"]; col=cond["column_index"]; op=cond["operator_index"]; val=cond["condition"]
    if x is None:return "table",None
    if len(col)>1:return "multi",None
    if any(o!=0 for o in op):return "inequality",None
    sel,agg=sql["sel"],sql["agg"]
    if not 0<=sel<len(x["types"]) or agg not in range(6) or (agg in (4,5) and x["types"][sel]!="real"):return "gold",None
    if not col:return "supported",[sel,agg,0]
    k=(col[0],m.value(val[0],x["types"][col[0]]))
    if k not in x["candidates"]:return "ungrounded",None
    return "supported",[sel,agg,x["candidates"].index(k)]
def sqlanswer(p,x):
    if p is None or x is None:return None
    col,agg,wi=p
    if not 0<=col<len(x["types"]) or agg not in range(6) or not 0<=wi<len(x["candidates"]) or agg in (4,5) and x["types"][col]!="real":return None
    con=sqlite3.connect(":memory:")
    try:
        con.execute("CREATE TABLE t("+",".join("c%d %s"%(i,"REAL" if t=="real" else "TEXT") for i,t in enumerate(x["types"]))+")")
        con.executemany("INSERT INTO t VALUES ("+",".join("?" for _ in x["types"])+")",x["rows"])
        z="c%d"%col;f=["", "MAX","MIN","COUNT","SUM","AVG"][agg]
        expr=z if not f else f+"("+("*" if agg==3 else z)+")"
        w=x["candidates"][wi];query="SELECT "+expr+" FROM t"+("" if w is None else " WHERE c%d=?"%w[0])
        vals=[v[0] for v in con.execute(query,() if w is None else (w[1],))]
        vals=[round(float(v),9) if isinstance(v,(int,float)) else v for v in vals]
        return m.sha(sorted(vals,key=m.canonical))
    finally:con.close()
def expected(row,raw,x,b,score):
    i,table=raw[0],raw[1]["table"]["id"]; rr,gg=source_label(raw[1],x)
    pt,ph,z,p,rule=score
    decisions=[x is not None,rule is True]
    for value,k in zip((pt,ph,z),("text","hybrid","margin")):decisions.append(value is not None and value>=b["thresholds"][k])
    assert row["idx"]==i and row["table"]==m.sha(table)
    assert row["reason"]==rr and row["gold"]==gg and row["proposal"]==p
    assert row["scores"]==[pt,ph,z] and row["rule"]==rule and row["decisions"]==decisions
    answer=sqlanswer(p,x); assert row["valid"]==(answer is not None)
    if x is not None:assert answer==m.outcome(p,x)
def main():
    t=time.perf_counter();rep=json.loads(Path("report.json").read_text());cal=json.loads(Path("calibration.json").read_text())
    assert s.digest("frozen.pkl")==rep["model_sha"]==cal["model_sha"] and s.digest("test.parquet")==rep["test_sha"]
    b=pickle.loads(Path("frozen.pkl").read_bytes());assert b["thresholds"]==cal["thresholds"]
    dv,_,_=s.dataset("validation.parquet",3000);ds=s.scores(dv,b)
    # independently evaluate calibrated threshold choice
    for j,k in enumerate(("text","hybrid","margin")):
        grid=cal["calibration"][k]["grid"]; recal=[]
        yes=sum(r[4]=="supported" for r in dv);no=len(dv)-yes
        for threshold,cov,rej in grid:
            a=[d[j] is not None and d[j]>=threshold for d in ds]
            c=sum(a[i] for i,r in enumerate(dv) if r[4]=="supported")/yes
            v=sum(not a[i] for i,r in enumerate(dv) if r[4]!="supported")/no
            assert (c,v)==(cov,rej);recal.append([threshold,c,v])
        feasible=sorted([r for r in recal if r[1]>=.6 and r[2]>=.9],key=lambda r:(r[1],r[2],r[0]))
        enough=sorted([r for r in recal if r[1]>=.6],key=lambda r:(r[2],r[1],r[0]))
        chosen=(feasible or enough or sorted(recal,key=lambda r:(r[1],r[2],r[0])))[-1]
        assert chosen[0]==b["thresholds"][k]
    forbidden=s.read_tables("train.parquet")|s.read_tables("validation.parquet")
    raws=[];prior=set();a=[]
    for i,raw in enumerate(r for batch in m.pq.ParquetFile("test.parquet").iter_batches(batch_size=512) for r in batch.to_pylist()):
        tab=raw["table"]["id"]
        if i<11278:prior.add(tab);continue
        if tab in prior or tab in forbidden:continue
        x=s.input_only(raw["question"],raw["table"]);reason,gold=source_label(raw,x)
        # Gold perturbation cannot change input-only representation.
        fake=copy.copy(raw);fake["sql"]={"malformed":True}
        assert s.input_only(fake["question"],fake["table"])==x
        a.append((i,tab,raw["question"],x,reason,gold,s.num(x)));raws.append((i,raw))
    sc=s.scores(a,b);rows=rep["rows"];assert len(rows)==len(a)
    for row,raw,z,v in zip(rows,raws,a,sc):expected(row,raw,z[3],b,v)
    first=next(i for i,z in enumerate(a) if z[3] is not None)
    r=rows[first];bad=0
    for key,v in [("idx",-1),("table","wrong"),("reason","fake"),("gold",[-1,-1,-1]),("proposal",[-1,-1,-1]),("scores",[5,5,5]),("decisions",[not r["decisions"][0]]+r["decisions"][1:]),("valid",not r["valid"])]:
        corrupt={**r,key:v}
        try:expected(corrupt,raws[first],a[first][3],b,sc[first])
        except AssertionError:bad+=1
    assert bad==8
    summary={}
    for j,k in enumerate(rep["policies"]):
        counts=Counter();reasons=Counter()
        for r in rows:
            known=r["reason"]=="supported";ad=r["decisions"][j]
            counts["known" if known else "unknown"]+=1
            if ad:
                counts["accepted_known" if known else "accepted_unknown"]+=1
                if not known:reasons[r["reason"]]+=1
                if known and r["gold"]==r["proposal"] and r["valid"]:counts["exact"]+=1
                else:counts["wrong_admitted"]+=1
                if not r["valid"]:counts["invalid_proposal"]+=1
        summary[k]={**dict(counts),"unsupported_admitted_by_reason":dict(reasons)}
    result={"rows":len(rows),"decisions":5*len(rows),"source_labels":dict(Counter(r["reason"] for r in rows)),"summary":summary,"rejected_controls":bad,"audit_seconds":time.perf_counter()-t}
    Path("verification.json").write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=="__main__":main()
