"""SQLite atomic source-bound receipt ledger, synthetic only."""
import json, os, resource, sqlite3, statistics, subprocess, sys, tempfile, time
from pathlib import Path
from collections import Counter
from dataclasses import astuple
from tools.x631_obligation_ledger import Event, fixture, oracle, scan, KINDS

def encode(x): return json.dumps(x,separators=(",",":"))
def decode_receipt(s):
    label, complete, missing = json.loads(s)
    return label, complete, tuple(missing)

def connect(path):
    db=sqlite3.connect(path, isolation_level=None)
    db.execute("PRAGMA synchronous=FULL")
    return db

def init(path, manifest):
    db=connect(path)
    db.execute("PRAGMA journal_mode=WAL")
    db.executescript("""CREATE TABLE initial(task INTEGER PRIMARY KEY,rev INTEGER,value INTEGER);
    CREATE TABLE state(task INTEGER PRIMARY KEY,rev INTEGER,value INTEGER,done INTEGER);
    CREATE TABLE journal(seq INTEGER PRIMARY KEY,delivery TEXT UNIQUE,payload TEXT,receipt TEXT);""")
    db.executemany("INSERT INTO initial VALUES(?,?,?)", ((k,*v) for k,v in manifest.items()))
    db.executemany("INSERT INTO state VALUES(?,?,?,0)", ((k,*v) for k,v in manifest.items()))
    return db

def missing_state(db):
    return tuple(r[0] for r in db.execute("SELECT task FROM state WHERE done=0 ORDER BY task"))

def append(db, delivery, event, arm, fail=None):
    payload=encode(astuple(event));db.execute("BEGIN IMMEDIATE")
    try:
        old=db.execute("SELECT payload,receipt FROM journal WHERE delivery=?", (delivery,)).fetchone()
        if old:
            if old[0]!=payload: raise ValueError("delivery conflict")
            db.execute("COMMIT")
            return decode_receipt(old[1]),0
        db.execute("INSERT INTO journal(delivery,payload) VALUES(?,?)",(delivery,payload))
        if fail=="journal": os._exit(73)
        if arm=="index":
            row=db.execute("SELECT rev,value,done FROM state WHERE task=?",(event.task,)).fetchone()
            if event.kind=="revise":
                if not row or event.rev!=row[0]+1: raise ValueError("invalid revision")
                db.execute("UPDATE state SET rev=?,value=?,done=0 WHERE task=?",(event.rev,event.value,event.task))
                label="revision"
            elif event.kind!="receipt": raise ValueError("invalid kind")
            elif not row: label="unexpected"
            elif event.rev<row[0]: label="stale"
            elif event.rev>row[0]: label="future"
            elif event.value!=row[1]: label="wrong"
            elif row[2]: label="duplicate"
            else:
                label="accepted"
                db.execute("UPDATE state SET done=1 WHERE task=?",(event.task,))
            missing=missing_state(db);result=(label,not missing,missing);work=1
        else:
            manifest={t:(r,v) for t,r,v in db.execute("SELECT * FROM initial")}
            events=[Event(*json.loads(r[0])) for r in db.execute("SELECT payload FROM journal ORDER BY seq")]
            result=scan(manifest,events);work=len(events)
        if fail=="state": os._exit(73)
        db.execute("UPDATE journal SET receipt=? WHERE delivery=?",(encode(result),delivery))
        db.execute("COMMIT")
        if fail=="commit": os._exit(73)
        return result,work
    except Exception:
        if db.in_transaction: db.execute("ROLLBACK")
        raise

def audit(db, expected, events, arm):
    rows=db.execute("SELECT delivery,payload,receipt FROM journal ORDER BY seq").fetchall()
    if len(rows)!=len(events): return False
    if any((d,p,r)!=(str(i),encode(astuple(e)),encode(expected[i+1])) for i,((d,p,r),e) in enumerate(zip(rows,events))): return False
    return arm!="index" or missing_state(db)==expected[-1][2]

def cpu():
    child=resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time()+child.ru_utime+child.ru_stime

def run(path, manifest, events, ref, arm, crash=None):
    db=init(path,manifest);results=[];work=0;rec=0;conflicts=0;replays=0;ok=True
    for i,e in enumerate(events):
        delivery=str(i)
        if crash and i==len(events)//2:
            db.close()
            fails=crash
            p=subprocess.run([sys.executable,"-m","tools.x632_durable_obligations","child",str(path),delivery,encode(astuple(e)),arm,fails],capture_output=True,timeout=8)
            db=connect(path)
            committed=(fails=="commit");prefix=i+int(committed)
            ok &= p.returncode==73 and audit(db,ref[:prefix+1],events[:prefix],arm)
            rec+=1
        result,w=append(db,delivery,e,arm);work+=w;results.append(result)
        # Replaying original ID at each prefix must return the immutable receipt.
        replay,w=append(db,delivery,e,arm);work+=w
        ok &= replay==result and w==0
        replays+=1
        if i==len(events)//2:
            try: append(db,delivery,Event(e.kind,e.task,e.rev,e.value+1),arm)
            except ValueError: conflicts+=1
            else: ok=False
        ok &= audit(db,ref[:i+2],events[:i+1],arm)
    # An older receipt remains immutable even after a subsequent revision.
    if events:
        r,w=append(db,"0",events[0],arm);ok &= r==ref[1] and w==0
        replays+=1
    ok &= results==ref[1:] and db.execute("PRAGMA integrity_check").fetchone()==("ok",)
    size=sum(p.stat().st_size for p in path.parent.glob(path.name+"*"))
    db.close()
    return dict(ok=bool(ok),events=len(events),work=work,recoveries=rec,replays=replays,conflicts=conflicts,bytes=size)

def main():
    start=time.monotonic();c=cpu();counts={a:Counter() for a in ("index","scan")};timings={a:[] for a in counts};controls=0
    cases=[(n,s,k) for n in (8,16,32) for s in (23,53,101) for k in KINDS]
    with tempfile.TemporaryDirectory() as d:
        for j,(n,s,k) in enumerate(cases):
            m,ev=fixture(n,s,k);ref=oracle(m,ev)
            for a in (("index","scan") if j%2==0 else ("scan","index")):
                p=Path(d)/f"{j}-{a}.db";t=cpu()
                r=run(p,m,ev,ref,a);timings[a].append(cpu()-t)
                counts[a].update(r)
                if j<6:  # six conditions, each arm, two of each failpoint
                    fail=("journal","state","commit")[j%3]
                    p=Path(d)/f"crash-{j}-{a}.db"
                    q=run(p,m,ev,ref,a,fail)
                    counts[a].update({f"crash_{key}":value for key,value in q.items()})
        # Actual mutated durable receipt, stored payload, missing row and indexed state.
        for mutation in ("receipt","payload","delete","state"):
            m,ev=fixture(8,127,"revision");ref=oracle(m,ev)
            p=Path(d)/f"mutation-{mutation}.db";db=init(p,m)
            for i,e in enumerate(ev):append(db,str(i),e,"index")
            sql={"receipt":"UPDATE journal SET receipt='[]' WHERE seq=1","payload":"UPDATE journal SET payload='[]' WHERE seq=1","delete":"DELETE FROM journal WHERE seq=1","state":"UPDATE state SET done=0 WHERE task=0"}[mutation]
            db.execute(sql);controls+=not audit(db,ref,ev,"index");db.close()
    gates=[len(cases)==54,all(v["ok"]==54 for v in counts.values()),all(v["crash_ok"]==6 and v["crash_recoveries"]==6 for v in counts.values()),all(v["conflicts"]==54 and v["crash_conflicts"]==6 for v in counts.values()),all(v["replays"]==v["events"]+54 and v["crash_replays"]==v["crash_events"]+6 for v in counts.values()),controls==4]
    out=dict(gates=gates,fixtures=len(cases),arms={a:dict(v) for a,v in counts.items()},corruption_controls=controls,normal_cpu_s={a:sum(v) for a,v in timings.items()},median_case_cpu_s={a:statistics.median(v) for a,v in timings.items()},cpu_s=cpu()-c,wall_s=time.monotonic()-start,parent_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,child_peak_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    out["admission"]="SYNTHETIC_ONLY" if all(gates) and out["cpu_s"]<=60 and out["wall_s"]<=120 else "HOLD"
    print(json.dumps(out,indent=2))

if __name__=="__main__":
    if len(sys.argv)>1 and sys.argv[1]=="child":
        _,_,path,delivery,payload,arm,fail=sys.argv
        append(connect(path),delivery,Event(*json.loads(payload)),arm,fail)
        sys.exit(2)
    main()
