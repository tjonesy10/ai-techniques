"""Independent SQLite oracle and replay of policy-specific cache state."""
import sqlite3,json,time
from collections import Counter
from pathlib import Path
from fixture import workload
from derived_memory import digest
POLICIES=("global","split","scoped")
# Frozen independently of evaluator.
FAULTS={3:"pre",7:"mid",11:"post",15:"pre",19:"mid",23:"post"}
QFAULT={5,17}
def answer(con,v):
    where="" if v.group is None else " WHERE grp=?";args=() if v.group is None else (v.group,)
    if v.op=="bag":out=[r[0] for r in con.execute("SELECT val FROM source"+where+" ORDER BY val",args)]
    else:out=con.execute("SELECT "+v.op+"(val) FROM source"+where,args).fetchone()[0]
    return digest(out)
def check(a,b):assert a==b
def audit(c):
    initial,views,steps=workload(c["seed"],c["width"]);steps=steps[:24];p=c["policy"]
    con=sqlite3.connect(":memory:");con.execute("CREATE TABLE source(id INTEGER PRIMARY KEY,grp INTEGER,val INTEGER,meta INTEGER)")
    con.executemany("INSERT INTO source VALUES (?,?,?,?)",[(k,*v) for k,v in initial.items()])
    cache={};hist=[];expected_faults=[];stale=hits=scans=0;first=None
    for rev,(changes,wants) in enumerate(steps,1):
        point=FAULTS.get(rev)
        if point:expected_faults.append({"rev":rev,"command":"event","point":point,"exit":71})
        check(c["events"][rev-1],{"key":"e"+str(rev),"rev":rev,"replay":point=="post" or (point=="mid" and p=="split"),"payload":digest([rev-1,changes])})
        for rid,before,after in changes:
            assert con.execute("SELECT grp,val,meta FROM source WHERE id=?",(rid,)).fetchone()==before
            if after is None:con.execute("DELETE FROM source WHERE id=?",(rid,))
            else:con.execute("INSERT OR REPLACE INTO source VALUES (?,?,?,?)",(rid,*after))
        if p=="global":cache={}
        elif not (p=="split" and point=="mid"):
            for i in list(cache):
                v=views[i]
                for _,a,b in changes:
                    match=lambda z:z is not None and (v.group is None or z[0]==v.group)
                    am,bm=match(a),match(b)
                    if am!=bm or (am and bm and v.op!="count" and a[1]!=b[1]):
                        del cache[i];break
        if rev>1:
            orig=hist[-24];check(c["history"][rev-2],{**orig,"replay":True,"fresh":False,"current":rev})
        assert c["probes"][rev-1]==[True]*4
        if rev in QFAULT:expected_faults.append({"rev":rev,"command":"query","point":"query","exit":71})
        n=con.execute("SELECT count(*) FROM source").fetchone()[0]
        for j,i in enumerate(wants):
            ref=answer(con,views[i]);hit=i in cache
            if hit:a,computed=cache[i];hits+=1
            else:a,computed=ref,rev;cache[i]=(a,computed);scans+=n
            e={"key":"q%d-%d"%(rev,j),"view":i,"rev":rev,"answer":a,"computed":computed,"hit":hit,"scans":0 if hit else n,"replay":rev in QFAULT and j==0,"fresh":True,"current":rev}
            row=c["rows"][(rev-1)*24+j];check(row,e);hist.append(e)
            stale+=row["answer"]!=ref
            if first is None:first=(row,e)
    counts={"events":24,"queries":576,"source":con.execute("SELECT count(*) FROM source").fetchone()[0],"cache":len(cache)}
    check(c["counts"],counts);check(c["source_hash"],digest(con.execute("SELECT id,grp,val,meta FROM source ORDER BY id").fetchall()));con.close()
    db=sqlite3.connect("file:"+str(c["seed"])+"-"+p+".sqlite?mode=ro",uri=True)
    check(db.execute("PRAGMA integrity_check").fetchone(),("ok",))
    check(db.execute("SELECT rev FROM meta WHERE id=1").fetchone(),(24,))
    check(digest(db.execute("SELECT id,grp,val,meta FROM source ORDER BY id").fetchall()),c["source_hash"])
    for e in c["events"]:
        payload,rev=db.execute("SELECT payload,rev FROM events WHERE k=?",(e["key"],)).fetchone()
        check(rev,e["rev"]);check(digest(json.loads(payload)),e["payload"])
    for q in c["rows"]:
        check(db.execute("SELECT view,rev,answer,computed,hit,scans FROM queries WHERE k=?",(q["key"],)).fetchone(),(q["view"],q["rev"],q["answer"],q["computed"],int(q["hit"]),q["scans"]))
    for table,n in counts.items():check(db.execute("SELECT count(*) FROM "+table).fetchone(),(n,))
    db.close()
    check(c["faults"],expected_faults);assert len(c["history"])==23 and len(c["rows"])==576 and len(c["events"])==24 and len(c["probes"])==24
    if p!="split":assert stale==0
    return {"seed":c["seed"],"width":c["width"],"policy":p,"fresh":576,"stale":stale,"hits":hits,"scans":scans,"actual_exits":len(expected_faults),"historical":23,"probes":96,"event_receipts":24,"query_receipts":576,"db_bytes":c["db_bytes"],"elapsed_seconds":c["elapsed_seconds"]},first
def main():
    t=time.perf_counter();report=json.loads(Path("report.json").read_text());result=[];bad=0
    assert [(c["seed"],c["width"],c["policy"]) for c in report["cases"]]==[(s,w,p) for s,w in [(6501,1),(6502,8)] for p in POLICIES]
    for c in report["cases"]:
        metrics,pair=audit(c);result.append(metrics)
        if not bad:
            r,e=pair
            for k,v in [("key","fake"),("rev",-1),("view",-1),("answer","fake"),("computed",-1),("fresh",False),("current",-1),("replay",True)]:
                try:check({**r,k:v},e)
                except AssertionError:bad+=1
    assert bad==8 and any(x["stale"] for x in result if x["policy"]=="split")
    out={"cases":result,"corruptions_rejected":bad,"audit_seconds":time.perf_counter()-t}
    Path("verification.json").write_text(json.dumps(out,indent=2));print(json.dumps(out))
if __name__=="__main__":main()
