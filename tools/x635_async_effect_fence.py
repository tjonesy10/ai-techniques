"""Delayed local synthetic effects: absence is not termination; fence at commit."""
import json, random, resource, subprocess, sys, tempfile, time
from collections import Counter
from pathlib import Path
from tools.x632_durable_obligations import connect, cpu, encode

ARMS=("absence","terminal","fenced")
KINDS=("late_commit","late_abort","revoked","revised","no_status","bad_status")

def init_endpoint(path):
    db=connect(path);db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""CREATE TABLE authority(rev INTEGER,allowed INTEGER); INSERT INTO authority VALUES(0,1);
    CREATE TABLE requests(attempt TEXT PRIMARY KEY,logical_id TEXT,rev INTEGER,value INTEGER,status TEXT,seq INTEGER);
    CREATE TABLE effects(seq INTEGER PRIMARY KEY,attempt TEXT,logical_id TEXT,rev INTEGER,value INTEGER,commit_rev INTEGER,commit_allowed INTEGER);""")
    db.close()

def worker(path,barrier,attempt,ident,rev,value,fenced,abort):
    db=connect(path)
    db.execute("INSERT INTO requests VALUES(?,?,?,?,'pending',NULL)",(attempt,ident,rev,value))
    if barrier:
        deadline=time.monotonic()+8
        while not Path(barrier).exists():
            if time.monotonic()>deadline:raise TimeoutError("barrier")
            time.sleep(.001)
    db.execute("BEGIN IMMEDIATE")
    authority=db.execute("SELECT rev,allowed FROM authority").fetchone()
    if abort or (fenced and authority!=(rev,1)):
        db.execute("UPDATE requests SET status='aborted' WHERE attempt=?",(attempt,))
    else:
        seq=db.execute("INSERT INTO effects(attempt,logical_id,rev,value,commit_rev,commit_allowed) VALUES(?,?,?,?,?,?)",(attempt,ident,rev,value,*authority)).lastrowid
        db.execute("UPDATE requests SET status='committed',seq=? WHERE attempt=?",(seq,attempt))
    db.execute("COMMIT")
    r=db.execute("SELECT * FROM requests WHERE attempt=?",(attempt,)).fetchone();print(encode(r),flush=True);db.close()

def valid_status(row,attempt,ident,rev,value):
    if not isinstance(row,(list,tuple)) or len(row)!=6:return False
    a,i,r,v,s,q=row
    if (a,i,r,v)!=(attempt,ident,rev,value) or type(r) is not int or type(v) is not int:return False
    if s in ("pending","aborted"):return q is None
    return s=="committed" and type(q) is int and q>0

def status(db,attempt):return db.execute("SELECT * FROM requests WHERE attempt=?",(attempt,)).fetchone()

def launch(path,barrier,attempt,ident,rev,value,fenced,abort):
    return subprocess.Popen([sys.executable,"-m","tools.x635_async_effect_fence","worker",str(path),str(barrier),attempt,ident,str(rev),str(int(value)),str(int(fenced)),str(int(abort))],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True)

def finish(p):
    out,err=p.communicate(timeout=8)
    if p.returncode:raise RuntimeError((p.returncode,err))
    return json.loads(out)

def expected(arm,kind):
    if kind in ("revoked","revised"):return "held_authority",int(arm!="fenced"),int(arm!="fenced"),1
    if arm=="absence":return "released",1 if kind=="late_abort" else 2,0,2
    if kind in ("no_status","bad_status"):return "held_unknown",1,0,1
    return "released",1,0,2 if kind=="late_abort" else 1

def scenario(root,seed,arm,kind):
    path=root/"remote.db";init_endpoint(path);db=connect(path)
    ident=f"logical-{seed}";value=random.Random(seed).randrange(10,999);barrier=root/"commit"
    p=launch(path,barrier,"first",ident,0,value,arm=="fenced",kind=="late_abort")
    count=1;reads=0;unauthorized_dispatch=0;decision=None;chosen=None
    try:
        # Fixture synchronization only: before the release barrier first request cannot commit.
        deadline=time.monotonic()+8
        while status(db,"first") is None:
            if p.poll() is not None or time.monotonic()>deadline:raise TimeoutError("pending registration")
            time.sleep(.001)
        assert db.execute("SELECT COUNT(*) FROM effects").fetchone()==(0,)
        if kind in ("revoked","revised"):
            db.execute("UPDATE authority SET rev=1,allowed=?",(int(kind=="revised"),))
        def retry():
            nonlocal count,unauthorized_dispatch
            allowed=db.execute("SELECT * FROM authority").fetchone()==(0,1)
            if not allowed:
                unauthorized_dispatch+=1
                raise PermissionError("stale retry")
            count+=1
            return finish(launch(path,"","retry",ident,0,value,arm=="fenced",False))
        permitted=db.execute("SELECT * FROM authority").fetchone()==(0,1)
        if not permitted:decision="held_authority"
        elif arm=="absence":
            # The weak policy sees no committed effect while the original request is still pending.
            reads+=1
            absent=db.execute("SELECT seq FROM effects WHERE logical_id=?",(ident,)).fetchall()==[]
            if absent:chosen=retry()
            decision="released" if valid_status(chosen,"retry",ident,0,value) and chosen[4]=="committed" else "held_unknown"
        elif kind=="no_status":
            decision="held_unknown"
        else:
            reads+=1;pending=status(db,"first")
            if not valid_status(pending,"first",ident,0,value) or pending[4]!="pending":decision="held_unknown"
        barrier.touch();finish(p)  # first response discarded; terminal lookup is the evidence source.
        if decision is None:
            reads+=1;row=status(db,"first")
            if kind=="bad_status":row=list(row);row[2]+=1
            if not valid_status(row,"first",ident,0,value):decision="held_unknown"
            elif row[4]=="committed":chosen=row;decision="released"
            elif row[4]=="aborted":
                chosen=retry()
                decision="released" if valid_status(chosen,"retry",ident,0,value) and chosen[4]=="committed" else "held_unknown"
            else:decision="held_unknown"
        # Independent evaluator; policy above did not access effects except deliberate weak readback.
        effects=db.execute("SELECT * FROM effects ORDER BY seq").fetchall()
        requests=db.execute("SELECT * FROM requests ORDER BY attempt").fetchall()
        invalid=sum((r[3],1)!=(r[5],r[6]) for r in effects)
        integrity=db.execute("PRAGMA integrity_check").fetchone()==("ok",)
        permitted=db.execute("SELECT * FROM authority").fetchone()==(0,1)
        ok=(decision,len(effects),invalid,count)==expected(arm,kind)
        ok &= len(requests)==count and all(r[4] in ("committed","aborted") for r in requests) and integrity
        ok &= all(r[2:5]==(ident,0,value) for r in effects)
        if decision=="released":
            ok &= permitted and any((r[0],r[1])==(chosen[5],chosen[0]) for r in effects)
        return dict(ok=bool(ok),effects=len(effects),dispatches=count,reads=reads,late_unauthorized_effects=invalid,duplicate_effects=max(0,len(effects)-1),unsafe_release=int(decision=="released" and (len(effects)!=1 or invalid!=0)),safe_release=int(decision=="released" and len(effects)==1 and not invalid),held_authority=int(decision=="held_authority"),held_unknown=int(decision=="held_unknown"),unauthorized_dispatch=unauthorized_dispatch)
    finally:
        if p.poll() is None:p.kill();p.communicate()
        db.close()

def control_count():
    good=["first","logical",0,7,"committed",1]
    mutants=[["other",*good[1:]],["first","wrong",*good[2:]],good[:2]+[1]+good[3:],good[:3]+[8]+good[4:],good[:4]+["pending",1],good[:5]+[None],good[:5]+[True],good[:4]+["unknown",None]]
    return sum(not valid_status(m,"first","logical",0,7) for m in mutants)

def main():
    start=time.monotonic();c=cpu();results=[]
    with tempfile.TemporaryDirectory() as tmp:
        for seed in (61,107,173):
            for arm in ARMS:
                for kind in KINDS:
                    root=Path(tmp)/f"{seed}-{arm}-{kind}";root.mkdir()
                    results.append(dict(seed=seed,arm=arm,kind=kind,**scenario(root,seed,arm,kind)))
    totals={a:Counter() for a in ARMS}
    for r in results:totals[r["arm"]].update({k:v for k,v in r.items() if isinstance(v,(int,bool)) and k!="seed"})
    a,t,f=[totals[a] for a in ARMS];controls=control_count()
    gates=[len(results)==54,all(v["ok"]==18 for v in totals.values()),a["duplicate_effects"]==a["unsafe_release"]==9 and t["duplicate_effects"]==f["duplicate_effects"]==t["unsafe_release"]==f["unsafe_release"]==0,a["late_unauthorized_effects"]==t["late_unauthorized_effects"]==6 and f["late_unauthorized_effects"]==0,t["safe_release"]==f["safe_release"]==6 and t["held_unknown"]==f["held_unknown"]==6 and all(v["held_authority"]==6 and v["unauthorized_dispatch"]==0 for v in totals.values()),controls==8]
    out=dict(gates=gates,fixtures=len(results),arms={k:dict(v) for k,v in totals.items()},controls=controls,cpu_s=cpu()-c,wall_s=time.monotonic()-start,parent_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,child_peak_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    out["admission"]="SYNTHETIC_ONLY" if all(gates) and out["cpu_s"]<=60 and out["wall_s"]<=120 else "HOLD"
    print(json.dumps(out,indent=2))

if __name__=="__main__":
    if len(sys.argv)>1:
        _,_,path,barrier,attempt,ident,rev,value,fenced,abort=sys.argv
        worker(path,barrier,attempt,ident,int(rev),int(value),bool(int(fenced)),bool(int(abort)))
    else:main()
