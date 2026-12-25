"""Independent SQLite reference and receipt replay."""
import sqlite3,json,time,copy
from pathlib import Path
from collections import Counter
from fixture import workload,POLICIES
from derived_memory import digest,canonical

def reference(con,v):
    where="" if v.group is None else " WHERE grp=?"
    args=() if v.group is None else (v.group,)
    ids={r[0] for r in con.execute("SELECT id FROM source"+where,args)}
    if v.op=="bag":result=[r[0] for r in con.execute("SELECT val FROM source"+where+" ORDER BY val",args)]
    else:result=con.execute("SELECT "+v.op+"(val) FROM source"+where,args).fetchone()[0]
    return digest(result),ids,result
def compare(row,expected):
    assert row==expected
def case(c):
    initial,views,steps=workload(c["seed"],c["width"]);p=c["policy"]
    assert c["fixture_sha"]==digest([initial,[[v.group,v.op] for v in views],steps])
    con=sqlite3.connect(":memory:");con.execute("CREATE TABLE source (id INTEGER PRIMARY KEY,grp INTEGER,val INTEGER,meta INTEGER)")
    con.executemany("INSERT INTO source VALUES (?,?,?,?)",[(k,*v) for k,v in initial.items()])
    cache={};dirty=set();checks=scans=hits=misses=stale=0;pos=0;first=None
    stale_by=Counter()
    for rev,(changes,wants) in enumerate(steps,1):
        for rid,old,new in changes:
            before=con.execute("SELECT grp,val,meta FROM source WHERE id=?",(rid,)).fetchone()
            assert before==old
            if p in ("row","scan","indexed"):
                for i in sorted(cache.keys()-dirty):
                    v=views[i]
                    if p=="indexed" and v.group is not None and not any(z is not None and z[0]==v.group for z in (old,new)):continue
                    checks+=1
                    if p=="row":changed=rid in cache[i][2]
                    else:
                        present=[z is not None and (v.group is None or z[0]==v.group) for z in (old,new)]
                        changed=present[0]!=present[1] or (all(present) and v.op!="count" and old[1]!=new[1])
                    if changed:dirty.add(i)
            if new is None:con.execute("DELETE FROM source WHERE id=?",(rid,))
            else:con.execute("INSERT OR REPLACE INTO source VALUES (?,?,?,?)",(rid,*new))
        n=con.execute("SELECT count(*) FROM source").fetchone()[0]
        for i in wants:
            target,ids,result=reference(con,views[i])
            e=cache.get(i);hit=p!="always" and e is not None and i not in dirty and (p!="global" or e[1]==rev)
            if hit:hits+=1
            else:
                misses+=1;scans+=n;e=(target,rev,ids if p=="row" else set(),result)
                if p!="always":cache[i]=e;dirty.discard(i)
            expected={"view":i,"revision":rev,"computed":e[1],"hit":hit,"answer":e[0],"scans":scans,"checks":checks}
            row=c["rows"][pos];compare(row,expected);pos+=1
            if first is None:first=(row,expected)
            if row["answer"]!=target:
                stale+=1;stale_by[views[i].op]+=1
    con.close()
    assert pos==len(c["rows"])
    metrics=c["metrics"]
    size=len(canonical({"entries":{i:[e[3],e[1],sorted(e[2])] for i,e in cache.items()},"dirty":sorted(dirty)}).encode())
    assert [hits,misses,scans,checks,size]==[metrics[k] for k in ("hits","misses","source_rows_examined","dependency_checks","cache_bytes")]
    if p!="row":assert stale==0
    return {"seed":c["seed"],"width":c["width"],"policy":p,"requests":pos,"stale":stale,"stale_by_op":dict(stale_by),**metrics},first
def main():
    t=time.perf_counter();report=json.loads(Path("report.json").read_text());out=[];bad=0
    assert [(c["seed"],c["width"],c["policy"]) for c in report["cases"]]==[(s,w,p) for s,w in [(6401,1),(6402,8)] for p in POLICIES]
    for c in report["cases"]:
        result,pair=case(c);out.append(result)
        if not bad:
            row,expected=pair
            for k,v in [("view",-1),("revision",-1),("computed",-1),("hit",not row["hit"]),("answer","fake"),("scans",-1),("checks",-1),("extra",1)]:
                try:compare({**row,k:v},expected)
                except AssertionError:bad+=1
    assert bad==8 and any(c["stale"]>0 for c in out if c["policy"]=="row")
    result={"cases":out,"receipts":sum(c["requests"] for c in out),"corruptions_rejected":bad,"audit_seconds":time.perf_counter()-t}
    Path("verification.json").write_text(json.dumps(result,indent=2));print(json.dumps(result))
if __name__=="__main__":main()
