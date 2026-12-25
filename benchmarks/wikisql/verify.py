"""Independent typed SQL execution, no model SQL text. Rebuild source scope."""
import copy,json,sqlite3,sys,time,hashlib
from pathlib import Path
from .model import read,sha,canonical

def sqlanswer(db,x,p):
    if p is None:return None
    if not isinstance(p,list) or len(p)!=3:return None
    col,agg,where=p
    if any(type(v)is not int for v in p) or not 0<=col<len(x["types"]) or not 0<=agg<6 or not 0<=where<len(x["candidates"]):return None
    if agg in (4,5) and x["types"][col]!="real":return None
    db.execute("DROP TABLE IF EXISTS input")
    db.execute("CREATE TABLE input("+",".join(f"c{i} "+("REAL" if typ=="real" else "TEXT") for i,typ in enumerate(x["types"]))+")")
    db.executemany("INSERT INTO input VALUES("+",".join("?" for _ in x["types"])+")",x["rows"])
    expr=f"c{col}" if agg==0 else ("","MAX","MIN","COUNT","SUM","AVG")[agg]+f"(c{col})"
    w=x["candidates"][where]
    result=[r[0] for r in db.execute("SELECT "+expr+" FROM input"+(f" WHERE c{w[0]}=?" if w is not None else ""),() if w is None else (w[1],))]
    normalized=[round(float(v),9) if isinstance(v,(int,float)) else v for v in result]
    return sha(sorted(normalized,key=canonical))
def check(db,x,r,gate):
    assert r["idx"]==x["idx"] and r["table_hash"]==sha(x["table"]) and r["gold"]==x["gold"]
    ans=sqlanswer(db,x,r["gold"]);assert ans==r["gold_answer"]
    assert set(r["receipts"])=={"rule","learned","rule-select","gate"}
    for p,rec in r["receipts"].items():
        query=rec["query"];assert sqlanswer(db,x,query)==rec["answer_hash"]
        if p!="gate":assert type(query)is list and len(query)==3
    expected=r["receipts"]["learned"]["query"] if gate is not None and r["margin"]>=gate else None
    assert r["receipts"]["gate"]["query"]==expected
    assert r["receipts"]["rule-select"]["query"][1:]==r["receipts"]["learned"]["query"][1:]
def main(path,dest):
    ts=time.perf_counter()
    report=json.loads(Path(path).read_text());xs,meta,_=read("datafiles/test.parquet",4000)
    assert hashlib.sha256(Path("datafiles/test.parquet").read_bytes()).hexdigest()==report["test_sha"] and meta==report["meta"]
    assert len(xs)==len(report["rows"])
    db=sqlite3.connect(":memory:");summary={}
    gate=report["frozen"]["gate"]
    for x,r in zip(xs,report["rows"]):
        check(db,x,r,gate)
        for policy,receipt in r["receipts"].items():
            p=receipt["query"];result=receipt["answer_hash"];g=x["gold"]
            s=summary.setdefault(policy+"/"+("none" if g[2]==0 else "one"),dict(total=0,accepted=0,logical=0,execution=0,false_execution=0,selection=0,aggregation=0,condition=0))
            s["total"]+=1;s["accepted"]+=result is not None;s["logical"]+=p==g
            ex=result is not None and result==r["gold_answer"];s["execution"]+=ex;s["false_execution"]+=ex and p!=g
            if p is not None:
                for k,f in enumerate(("selection","aggregation","condition")):s[f]+=p[k]==g[k]
    assert summary==report["summary"]
    base=report["rows"][0];x=xs[0]
    mutations=[lambda r:r.__setitem__("idx",-1),lambda r:r.__setitem__("table_hash","wrong"),
               lambda r:r.__setitem__("gold_answer","wrong"),lambda r:r["receipts"]["rule"].__setitem__("answer_hash","wrong"),
               lambda r:r["receipts"]["rule"].__setitem__("query",[-1,0,0]),lambda r:r["receipts"]["gate"].__setitem__("query",["DROP TABLE",0,0]),
               lambda r:r["receipts"]["rule-select"]["query"].__setitem__(1,99)]
    controls=0
    for mutate in mutations:
        r=copy.deepcopy(base);mutate(r)
        try:check(db,x,r,gate)
        except (AssertionError,ValueError,TypeError):controls+=1
    assert controls==len(mutations)
    out={"rows":len(xs),"receipts":len(xs)*4,"corruptions_rejected":controls,"audit_seconds":time.perf_counter()-ts}
    Path(dest).write_text(json.dumps(out,indent=2)+"\n");print(out)
if __name__=="__main__":main(*sys.argv[1:])
