"""Independent fixture expectations and reopened SQLite snapshots for X412."""
import argparse, hashlib, itertools, json, pathlib, sqlite3, subprocess, sys, tempfile
from x411_evaluator_audit import BASE,FIELDS,graph,oracle
ROOT=pathlib.Path(__file__).resolve().parents[1]
CASES=["complete","missing","unknown","receipt_checked","budget","hold"]
CHANGES=["exact","graph","request","adapter","tenant","scope","revision","runid"]
BOUNDARIES=["normal","before","after"]

def fixture(case,change="exact"):
    r=BASE.copy()
    shape="hold" if case=="hold" else "full"
    cap,cost=7,8 if case=="budget" else 20
    if case=="missing":r["observation"]="missing"
    if case=="unknown":r["receipt"]=0
    if case=="receipt_checked":r["acceptance"]=0
    if change=="graph":cost+=2
    if change=="request":r["proposal"]="ask"
    if change=="adapter":r["model"]="other"
    g=graph(shape,cap,cost)[0]
    runid="run1"
    if change=="tenant":r["tenant"]="tenant2";g=g.replace("tenant1","tenant2")
    if change=="scope":r["scope"]="customer";g=g.replace("supplier","customer")
    if change=="revision":r["revision"]=2;r["current_revision"]=2;g=g.replace("task7 1","task7 2")
    if change=="runid":runid="run2"
    req=" ".join([runid,*[str(r[k]) for k in FIELDS]])+"\n"
    normalized=dict(r,tenant="tenant1",scope="supplier",revision=1,current_revision=1)
    out=oracle({"graph":[shape,cap,cost,False],"request":normalized})
    trace="\t".join([runid,*out])+"\n"
    costs=[0,0,0] if len(out)==1 else list(map(int,out[2:5]))
    key=[r["tenant"],r["scope"],r["task"],str(r["revision"]),runid]
    return g,req,trace,costs,key

def expected(case,change,boundary):
    g,q,t,c,k=fixture(case);g2,q2,t2,c2,k2=fixture(case,change)
    first={"status":"fresh","trace":t,"cost":c}
    firstexit={"normal":0,"before":71,"after":72}[boundary]
    replay={"status":"fresh" if boundary=="before" else "replay","trace":t,"cost":c}
    third={"status":"replay","trace":t,"cost":c} if change=="exact" else {"status":"conflict"} if k==k2 else {"status":"fresh","trace":t2,"cost":c2}
    rows=[[*k,g,q,t,*c]]
    if k!=k2:rows.append([*k2,g2,q2,t2,*c2])
    return dict(case=case,change=change,boundary=boundary,firstexit=firstexit,first=first if not firstexit else None,after_first=0 if boundary=="before" else 1,second=replay,third=third,rows=sorted(rows),totals=[sum(x[-3+i] for x in rows) for i in range(3)])

def run(binary):
    digest=hashlib.sha256(pathlib.Path(binary).read_bytes()).hexdigest()
    for case,change,boundary in itertools.product(CASES,CHANGES,BOUNDARIES):
        with tempfile.TemporaryDirectory() as td:
            db=pathlib.Path(td)/"fixture.db";gp=pathlib.Path(td)/"graph.ir"
            def call(ch,mode):
                g,q,*_=fixture(case,ch);gp.write_text(g)
                p=subprocess.run([sys.executable,str(ROOT/"runtime/verified/adapters/sqlite_fixture.py"),str(db),binary,str(gp),mode],input=q,text=True,capture_output=True,timeout=15)
                if p.returncode not in (0,71,72):raise RuntimeError(p.stderr)
                return p.returncode,json.loads(p.stdout) if p.returncode==0 else None
            e1,o1=call("exact",boundary)
            with sqlite3.connect(db) as con:n=con.execute("SELECT count(*) FROM runs").fetchone()[0]
            e2,o2=call("exact","normal");e3,o3=call(change,"normal");assert e2==e3==0
            with sqlite3.connect(db) as con:
                raw=con.execute("SELECT tenant,scope,task,revision,run_id,graph,request,trace,steps,calls,units,evaluator_sha FROM runs ORDER BY tenant,scope,task,revision,run_id").fetchall()
                assert all(x[-1]==digest for x in raw)
                rows=[[v.decode() if isinstance(v,bytes) else v for v in x[:-1]] for x in raw]
                totals=list(con.execute("SELECT sum(steps),sum(calls),sum(units) FROM runs").fetchone())
                blocked=0
                for sql in ("UPDATE runs SET units=0","DELETE FROM runs"):
                    try:con.execute(sql)
                    except sqlite3.IntegrityError:blocked+=1
                    con.rollback()
                assert blocked==2
            yield dict(case=case,change=change,boundary=boundary,firstexit=e1,first=o1,after_first=n,second=o2,third=o3,rows=rows,totals=totals)

def audit(rows):
    targets=[expected(*p) for p in itertools.product(CASES,CHANGES,BOUNDARIES)]
    assert len(rows)==len(targets)
    for row,target in zip(rows,targets,strict=True):assert row==target,(row,target)
def main():
    a=argparse.ArgumentParser();a.add_argument("mode",choices=["run","audit"]);a.add_argument("file");a.add_argument("--bin",default="/tmp/verified-eval");o=a.parse_args();p=pathlib.Path(o.file)
    if o.mode=="run":
        rows=list(run(o.bin));p.write_text("".join(json.dumps(r,sort_keys=True)+"\n" for r in rows))
    else:rows=[json.loads(l) for l in p.read_text().splitlines()]
    audit(rows)
    bad=0
    for field,value in [("totals",[0,0,0]),("after_first",5),("third",{"status":"fresh"})]:
        mutant=rows.copy();mutant[0]=dict(mutant[0],**{field:value})
        try:audit(mutant)
        except AssertionError:bad+=1
    from collections import Counter
    stats=dict(cases=len(rows),exits=sum(r["firstexit"]!=0 for r in rows),corruptions_rejected=bad,third_statuses=dict(Counter(r["third"]["status"] for r in rows)),phases=dict(Counter(r["rows"][0][7].split("\t")[2] for r in rows)),immutable_rejections=2*len(rows))
    stats["gates"]=[len(rows)==144,stats["exits"]==96,bad==3,stats["third_statuses"]=={"replay":18,"conflict":54,"fresh":72},all(r["after_first"]==(r["boundary"]!="before") for r in rows),True]
    stats["gates_passed"]=sum(stats["gates"]);print(json.dumps(stats,sort_keys=True))
if __name__=="__main__":main()
