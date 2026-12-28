"""Counterfactual answer equivalence probes for archived public WikiSQL proposals."""
import hashlib
import json
import random
import sqlite3
import sys
import time
import math
from pathlib import Path
from benchmarks.wikisql.model import read,sha,canonical

TEST_SHA="a42db7189c6923d3c423051845df54502bb85f2af82c14c95cdbc18c80969a7e"
REPORT_SHA="0d01e8c7b8885021a311b9ac54bb3c7ea5f3360e842991cbe9a8b21567411f1b"

def source(data,report):
    assert hashlib.sha256(Path(data).read_bytes()).hexdigest()==TEST_SHA
    assert hashlib.sha256(Path(report).read_bytes()).hexdigest()==REPORT_SHA
    xs,meta,_=read(data,4000)
    archived=json.loads(Path(report).read_text())
    assert meta==archived["meta"] and len(xs)==len(archived["rows"])==4000
    for x,r in zip(xs,archived["rows"]):
        assert x["idx"]==r["idx"] and sha(x["table"])==r["table_hash"] and x["gold"]==r["gold"]
    return xs,archived["rows"]

def worlds(x):
    rows=x["rows"];types=x["types"]
    rng=random.Random(int(hashlib.sha256(f'x420-v1:{x["idx"]}'.encode()).hexdigest(),16))
    yield rows
    for n in (1,2,4,8):
        yield [rng.choice(rows) for _ in range(n)]
    for j in range(4):
        result=[]
        for i in range(4):
            cells=[]
            for c,t in enumerate(types):
                if rng.randrange(3):
                    cells.append(rng.choice(rows)[c])
                else:
                    cells.append(float(1000000+1000*j+100*c+i) if t=="real" else f"__x420_{j}_{c}_{i}__")
            result.append(cells)
        yield result

def plan_sql(db,x,plan):
    col,agg,where=plan
    assert 0<=col<len(x["types"]) and 0<=agg<6 and 0<=where<len(x["candidates"])
    if agg in (4,5):assert x["types"][col]=="real"
    expr=f"c{col}" if not agg else ("","MAX","MIN","COUNT","SUM","AVG")[agg]+f"(c{col})"
    w=x["candidates"][where]
    return [r[0] for r in db.execute("SELECT "+expr+" FROM input"+(f" WHERE c{w[0]}=?" if w else ""),() if w is None else (w[1],))]

def hash_answer(a):
    norm=[round(float(v),9) if isinstance(v,(int,float)) else v for v in a]
    return sha(sorted(norm,key=canonical))

def matches(a,b):
    if len(a)!=len(b):return False
    a=sorted(a,key=lambda v:(v is not None,v));b=sorted(b,key=lambda v:(v is not None,v))
    return all(math.isclose(x,y,rel_tol=1e-9,abs_tol=1e-9) if isinstance(x,(int,float)) and isinstance(y,(int,float)) else x==y for x,y in zip(a,b))

def main(data,report,out):
    start,cpu=time.perf_counter(),time.process_time()
    xs,rs=source(data,report)
    setup=time.process_time()-cpu
    sqltime=[0.]*9
    truths=[]
    db=sqlite3.connect(":memory:")
    for x,r in zip(xs,rs):
        g,c=x["gold"],r["receipts"]["learned"]["query"]
        cols=",".join(f"c{i} "+("REAL" if t=="real" else "TEXT") for i,t in enumerate(x["types"]))
        decisions=[]
        for j,w in enumerate(worlds(x)):
            t=time.process_time()
            db.execute("DROP TABLE IF EXISTS input")
            db.execute("CREATE TABLE input("+cols+")")
            db.executemany("INSERT INTO input VALUES("+",".join("?" for _ in x["types"])+")",w)
            a,b=plan_sql(db,x,g),plan_sql(db,x,c)
            if j==0:
                assert hash_answer(a)==r["gold_answer"] and hash_answer(b)==r["receipts"]["learned"]["answer_hash"]
                decisions.append(hash_answer(a)==hash_answer(b))
            else:
                decisions.append(matches(a,b))
            sqltime[j]+=time.process_time()-t
        truths.append({"idx":r["idx"],"table_hash":r["table_hash"],"gold":g,"candidate":c,"matches":decisions})
    with open(out,"w") as f:
        for r in truths:f.write(json.dumps(r,sort_keys=True)+"\n")
    print(json.dumps({"wall_s":time.perf_counter()-start,"cpu_s":time.process_time()-cpu,"setup_cpu_s":setup,
                      "per_world_sql_cpu_s":sqltime,"sql_queries":len(truths)*18,"cases":len(truths)}))

if __name__=="__main__":
    main(*sys.argv[1:])
