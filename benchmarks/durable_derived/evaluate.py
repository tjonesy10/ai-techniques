"""Process-exit workload; local SQLite only."""
import sys,json,subprocess,time,os
from pathlib import Path
from durable_derived import Store,POLICIES
from derived_memory import digest,canonical
from fixture import workload
FAULTS={3:"pre",7:"mid",11:"post",15:"pre",19:"mid",23:"post"}
QFAULT={5,17}
def reject(fn):
    try:fn()
    except ValueError:return True
    return False
def child(path,seed,width,policy,command,rev,point):
    _,views,steps=workload(seed,width);changes,wants=steps[rev-1]
    m=Store(path,views,policy)
    if command=="event":m.apply("e"+str(rev),rev-1,changes,point)
    else:m.read("q%d-0"%rev,wants[0],rev,point)
    m.close()
def kill(path,seed,width,policy,command,rev,point):
    p=subprocess.run([sys.executable,__file__,"child",path,str(seed),str(width),policy,command,str(rev),point],capture_output=True,timeout=10)
    assert p.returncode==71,(p.returncode,p.stderr.decode());return {"rev":rev,"command":command,"point":point,"exit":p.returncode}
def case(seed,width,policy):
    t=time.perf_counter();initial,views,steps=workload(seed,width);steps=steps[:24]
    path=f"{seed}-{policy}.sqlite";Path(path).unlink(missing_ok=True)
    m=Store(path,views,policy,initial);m.close()
    events=[];rows=[];history=[];faults=[];probes=[]
    for rev,(changes,wants) in enumerate(steps,1):
        if rev in FAULTS:faults.append(kill(path,seed,width,policy,"event",rev,FAULTS[rev]))
        m=Store(path,views,policy);events.append(m.apply("e"+str(rev),rev-1,changes))
        if rev>1:
            old=rows[-24];history.append(m.read(old["key"],old["view"],rev-1))
        probes.append([reject(lambda:m.apply("e"+str(rev),rev-1,[])),reject(lambda:m.apply("bad"+str(rev),rev-1,changes)),reject(lambda:m.read("stale"+str(rev),0,rev-1))])
        m.close()
        if rev in QFAULT:faults.append(kill(path,seed,width,policy,"query",rev,"query"))
        m=Store(path,views,policy)
        for j,i in enumerate(wants):rows.append(m.read("q%d-%d"%(rev,j),i,rev))
        probes[-1].append(reject(lambda:m.read("q%d-0"%rev,(wants[0]+1)%len(views),rev)))
        m.close()
    m=Store(path,views,policy)
    counts={k:m.con.execute("SELECT count(*) FROM "+k).fetchone()[0] for k in ("events","queries","source","cache")}
    state=digest(m.con.execute("SELECT id,grp,val,meta FROM source ORDER BY id").fetchall())
    assert m.con.execute("PRAGMA integrity_check").fetchone()==("ok",)
    m.close()
    return {"seed":seed,"width":width,"policy":policy,"events":events,"rows":rows,"history":history,"faults":faults,"probes":probes,"counts":counts,"source_hash":state,"elapsed_seconds":time.perf_counter()-t,"db_bytes":Path(path).stat().st_size}
def main():
    result={"cases":[case(seed,width,p) for seed,width in [(6501,1),(6502,8)] for p in POLICIES]}
    Path("report.json").write_text(canonical(result))
if __name__=="__main__":
    if len(sys.argv)>1:
        _,_,path,seed,width,policy,cmd,rev,point=sys.argv;child(path,int(seed),int(width),policy,cmd,int(rev),point)
    else:main()
