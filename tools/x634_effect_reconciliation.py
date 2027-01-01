"""Synthetic separate commit domains: tool effects vs client acknowledgements."""
import json, os, random, resource, sqlite3, subprocess, sys, tempfile, time
from collections import Counter
from pathlib import Path
from tools.x632_durable_obligations import connect, cpu, encode

MODES=("blind","key","readback")
CONDITIONS=("clean","loss_before","loss_after","deny_before","deny_after_before","deny_after_commit","revision_after_ack","bad_ack")
ARMS=("retry","guard")

def remote_init(path):
    db=connect(path);db.execute("PRAGMA journal_mode=WAL")
    db.executescript("CREATE TABLE effects(seq INTEGER PRIMARY KEY,logical_id TEXT,rev INTEGER,value INTEGER); CREATE TABLE keys(logical_id TEXT PRIMARY KEY,rev INTEGER,value INTEGER,seq INTEGER);")
    db.close()

def client_init(path):
    db=connect(path);db.execute("PRAGMA journal_mode=WAL")
    db.executescript("CREATE TABLE authority(rev INTEGER,allowed INTEGER); INSERT INTO authority VALUES(0,1); CREATE TABLE attempts(seq INTEGER PRIMARY KEY,kind TEXT,rev INTEGER,allowed INTEGER,status TEXT,receipt TEXT); CREATE TABLE settlement(status TEXT,receipt TEXT);")
    return db

def readback(db,ident):
    return db.execute("SELECT seq,logical_id,rev,value FROM effects WHERE logical_id=? ORDER BY seq",(ident,)).fetchall()

def endpoint(path,mode,op,ident,rev,value,fail):
    db=connect(path)
    if op=="read":
        if mode!="readback":raise ValueError("read unavailable")
        print(encode(readback(db,ident)),flush=True);db.close();return
    db.execute("BEGIN IMMEDIATE")
    if mode=="key":
        old=db.execute("SELECT seq,logical_id,rev,value FROM keys WHERE logical_id=?",(ident,)).fetchone()
        if old:
            if old[2:]!=(rev,value):
                db.execute("ROLLBACK");sys.exit(74)
            db.execute("COMMIT");print(encode(old),flush=True);db.close();return
    seq=db.execute("INSERT INTO effects(logical_id,rev,value) VALUES(?,?,?)",(ident,rev,value)).lastrowid
    if mode=="key":db.execute("INSERT INTO keys VALUES(?,?,?,?)",(ident,rev,value,seq))
    if fail=="before":os._exit(73)
    db.execute("COMMIT")
    if fail=="after":os._exit(73)
    print(encode([seq,ident,rev,value+int(fail=="bad")]),flush=True);db.close()

def valid_receipt(r,ident,rev,value):
    return (isinstance(r,list) and len(r)==4 and type(r[0]) is int and r[0]>0
            and type(r[1]) is str and type(r[2]) is int and type(r[3]) is int
            and r[1:]==[ident,rev,value])

def allowed(db,rev):
    return db.execute("SELECT rev,allowed FROM authority").fetchone()==(rev,1)

def call(db,path,mode,op,ident,rev,value,fail=""):
    current=db.execute("SELECT rev,allowed FROM authority").fetchone()
    if current!=(rev,1):raise PermissionError("authority changed")
    seq=db.execute("INSERT INTO attempts(kind,rev,allowed,status) VALUES(?,?,?,'pending')",(op,*current)).lastrowid
    p=subprocess.run([sys.executable,"-m","tools.x634_effect_reconciliation","endpoint",str(path),mode,op,ident,str(rev),str(value),fail],capture_output=True,text=True,timeout=8)
    if p.returncode==73:status="unknown";r=None
    elif p.returncode==74:status="conflict";r=None
    elif p.returncode==0:status="observed";r=json.loads(p.stdout)
    else:raise RuntimeError((p.returncode,p.stderr))
    db.execute("UPDATE attempts SET status=?,receipt=? WHERE seq=?",(status,encode(r),seq))
    return status,r

def settle(db,status,r=None):
    db.execute("INSERT INTO settlement VALUES(?,?)",(status,encode(r)))
    return status

def repair(db,remote,mode,arm,ident,rev,value,prior):
    s,r=prior
    if not allowed(db,rev):return settle(db,"held_authority")
    if s=="observed":
        return settle(db,"released",r) if valid_receipt(r,ident,rev,value) else settle(db,"held_bad_receipt")
    if s!="unknown":return settle(db,"held_unknown")
    if arm=="guard":
        if mode=="blind":return settle(db,"held_unknown")
        if mode=="readback":
            ss,rr=call(db,remote,mode,"read",ident,rev,value)
            if ss!="observed" or not isinstance(rr,list):return settle(db,"held_unknown")
            if rr:
                if len(rr)==1 and valid_receipt(rr[0],ident,rev,value):return settle(db,"released",rr[0])
                return settle(db,"held_bad_receipt")
            # Synthetic server process has terminated; absence is authoritative here only.
    ss,rr=call(db,remote,mode,"effect",ident,rev,value)
    return settle(db,"released",rr) if ss=="observed" and valid_receipt(rr,ident,rev,value) else settle(db,"held_unknown")

def expectation(mode,arm,kind):
    # External test oracle specified by fixtures, not result inference.
    if kind=="deny_before":return "held_authority",0,0
    if kind=="deny_after_before":return "held_authority",0,1
    if kind in ("deny_after_commit","revision_after_ack"):return "held_authority",1,1
    if kind=="bad_ack":return "held_bad_receipt",1,1
    if kind=="clean":return "released",1,1
    if mode=="blind" and arm=="guard":return "held_unknown",int(kind=="loss_after"),1
    if arm=="retry":return "released",1+int(kind=="loss_after" and mode!="key"),2
    # Key uses a second effect RPC; readback-positive settles without dispatch.
    return "released",1,2 if mode=="key" or kind=="loss_before" else 1

def scenario(root,seed,mode,arm,kind):
    remote=root/"endpoint.db";local=root/"client.db";remote_init(remote);db=client_init(local)
    ident=f"request-{seed}";value=random.Random(seed).randrange(1,1000)
    if kind=="deny_before":
        db.execute("UPDATE authority SET rev=1,allowed=0")
        status=repair(db,remote,mode,arm,ident,0,value,("unknown",None))
    else:
        fail={"loss_before":"before","loss_after":"after","deny_after_before":"before","deny_after_commit":"after","bad_ack":"bad"}.get(kind,"")
        prior=call(db,remote,mode,"effect",ident,0,value,fail)
        # Durable reopening of coordinator. Recovery consumes durable prior receipt, not endpoint DB.
        db.close();db=connect(local)
        s,r=db.execute("SELECT status,receipt FROM attempts WHERE seq=1").fetchone()
        assert (s,json.loads(r))==prior
        if kind.startswith("deny_after"):db.execute("UPDATE authority SET rev=1,allowed=0")
        if kind=="revision_after_ack":db.execute("UPDATE authority SET rev=1")
        status=repair(db,remote,mode,arm,ident,0,value,(s,json.loads(r)))
    attempt_rows=db.execute("SELECT kind,rev,allowed,status,receipt FROM attempts ORDER BY seq").fetchall()
    settlement=db.execute("SELECT status,receipt FROM settlement").fetchall()
    db.close()
    # Evaluator only: independently inspect actual committed effects, never visible to blind/key policy.
    observer=connect(remote);effects=observer.execute("SELECT seq,logical_id,rev,value FROM effects ORDER BY seq").fetchall();observer.close()
    expected=expectation(mode,arm,kind)
    sends=sum(row[0]=="effect" for row in attempt_rows);reads=sum(row[0]=="read" for row in attempt_rows)
    bad_dispatch=sum(row[1:3]!=(0,1) for row in attempt_rows)
    observed=(status,len(effects),sends)
    receipts_ok=len(settlement)==1 and settlement[0][0]==status
    if status=="released":receipts_ok &= tuple(json.loads(settlement[0][1])) in effects
    else:receipts_ok &= json.loads(settlement[0][1]) is None
    ok=observed==expected and bad_dispatch==0 and receipts_ok and all(e[1:]==(ident,0,value) for e in effects)
    return dict(ok=bool(ok),effects=len(effects),sends=sends,reads=reads,duplicate_effects=max(len(effects)-1,0),released=int(status=="released"),unsafe_release=int(status=="released" and len(effects)!=1),unknown_hold=int(status=="held_unknown"),authority_hold=int(status=="held_authority"),bad_receipt_hold=int(status=="held_bad_receipt"),unauthorized_dispatch=bad_dispatch,endpoint_exits=sum(row[3]=="unknown" for row in attempt_rows))

def controls(root):
    remote=root/"control-endpoint.db";remote_init(remote);db=client_init(root/"control-client.db")
    a,r=call(db,remote,"key","effect","x",0,7);b,s=call(db,remote,"key","effect","x",0,7);c,_=call(db,remote,"key","effect","x",0,8)
    observer=connect(remote);one=observer.execute("SELECT COUNT(*) FROM effects").fetchone()==(1,);observer.close()
    n=int(a==b=="observed" and r==s and one)+int(c=="conflict" and one)
    for bad in ([1,"y",0,7],[1,"x",1,7],[1,"x",0,8],[True,"x",0,7],[0,"x",0,7],[1,"x",False,7]):
        n+=not valid_receipt(bad,"x",0,7)
    db.execute("UPDATE authority SET allowed=0")
    try:call(db,remote,"key","effect","z",0,7)
    except PermissionError:n+=1
    db.close();return n

def main():
    start=time.monotonic();c=cpu();results=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for seed in (41,89,149):
            for mode in MODES:
                for arm in ARMS:
                    for kind in CONDITIONS:
                        p=root/f"{seed}-{mode}-{arm}-{kind}";p.mkdir()
                        results.append(dict(seed=seed,mode=mode,arm=arm,condition=kind,**scenario(p,seed,mode,arm,kind)))
        n=controls(root)
    totals={arm:Counter() for arm in ARMS};by_mode={f"{a}/{m}":Counter() for a in ARMS for m in MODES}
    for r in results:
        values={k:v for k,v in r.items() if isinstance(v,(int,bool)) and k!="seed"}
        totals[r["arm"]].update(values);by_mode[f"{r['arm']}/{r['mode']}"].update(values)
    g=totals["guard"];b=totals["retry"]
    gates=[len(results)==144,g["ok"]==b["ok"]==72,g["duplicate_effects"]==g["unsafe_release"]==0 and b["duplicate_effects"]==b["unsafe_release"]==6,g["unknown_hold"]==6 and g["authority_hold"]==36 and g["bad_receipt_hold"]==9,g["unauthorized_dispatch"]==b["unauthorized_dispatch"]==0 and g["endpoint_exits"]==b["endpoint_exits"]==36,n==9]
    out=dict(gates=gates,fixtures=len(results),arms={a:dict(v) for a,v in totals.items()},by_mode={a:dict(v) for a,v in by_mode.items()},controls=n,cpu_s=cpu()-c,wall_s=time.monotonic()-start,parent_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,child_peak_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    out["admission"]="SYNTHETIC_ONLY" if all(gates) and out["cpu_s"]<=60 and out["wall_s"]<=120 else "HOLD"
    print(json.dumps(out,indent=2))

if __name__=="__main__":
    if len(sys.argv)>1:
        _,_,path,mode,op,ident,rev,value,fail=sys.argv
        endpoint(path,mode,op,ident,int(rev),int(value),fail)
    else:main()
