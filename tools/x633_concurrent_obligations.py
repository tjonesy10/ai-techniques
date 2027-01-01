"""Process-level concurrent synthetic delivery races with complete state audit."""
import json, subprocess, sys, tempfile, time, resource, random
from collections import Counter
from dataclasses import astuple
from pathlib import Path
from tools.x631_obligation_ledger import Event, oracle
from tools.x632_durable_obligations import init, connect, append, encode, decode_receipt, cpu

def full_audit(db, manifest, allowed, required=None):
    actual=dict((t,(r,v)) for t,r,v in db.execute("SELECT * FROM initial"))
    if actual!=manifest:return None
    rows=db.execute("SELECT delivery,payload,receipt FROM journal ORDER BY seq").fetchall()
    if len({r[0] for r in rows})!=len(rows):return None
    if required is not None and {r[0] for r in rows}!=set(required):return None
    events=[]; deliveries={}
    try:
        for d,p,r in rows:
            e=Event(*json.loads(p))
            if d not in allowed or e not in allowed[d]:return None
            events.append(e);deliveries[d]=(e,decode_receipt(r))
        ref=oracle(manifest,events)
    except (ValueError,TypeError,AssertionError,KeyError):return None
    if any(deliveries[d][1]!=ref[i+1] for i,(d,_,_) in enumerate(rows)):return None
    auth=dict(manifest)
    for e in events:
        if e.kind=="revise":auth[e.task]=(e.rev,e.value)
    expected=[(t,*auth[t],int(t not in ref[-1][2])) for t in sorted(manifest)]
    if db.execute("SELECT * FROM state ORDER BY task").fetchall()!=expected:return None
    if db.execute("PRAGMA integrity_check").fetchone()!=("ok",):return None
    return deliveries

def make(seed,kind):
    rng=random.Random(seed)
    m={t:(0,rng.randrange(100,900)) for t in range(5)}
    plan=[]
    for i in range(4):
        ops=[(f"own-{i}",Event("receipt",i,*m[i])),
             ("shared",Event("receipt",0,*m[0])),
             ("collision",Event("receipt",4,0,m[4][1]+i%2))]
        special=[("revise",Event("revise",1,1,m[1][1]+1)),
                 ("new-receipt",Event("receipt",1,1,m[1][1]+1)),
                 ("old-receipt",Event("receipt",1,*m[1])),
                 ("extra",Event("receipt",4,*m[4]))]
        if kind!="revision":
            special[0]=("extra-0",Event("receipt",4,*m[4]))
            special[1]=("extra-1",Event("receipt",2,*m[2]))
            special[2]=("extra-2",Event("receipt",3,*m[3]))
        ops.append(special[i]);plan.append(ops)
    allowed={}
    for ops in plan:
        for d,e in ops:allowed.setdefault(d,set()).add(e)
    return m,plan,allowed

def child(path,barrier,ops,fail):
    db=connect(path)
    deadline=time.monotonic()+8
    while not Path(barrier).exists():
        if time.monotonic()>deadline:raise TimeoutError("barrier")
        time.sleep(.001)
    for i,(d,raw) in enumerate(json.loads(ops)):
        e=Event(*raw)
        try:
            r,_=append(db,d,e,"index",fail if i==3 and fail else None)
            print(encode([d,raw,"receipt",r]),flush=True)
        except ValueError as e:
            if str(e)!="delivery conflict":raise
            print(encode([d,raw,"conflict",None]),flush=True)
    db.close()

def scenario(root,seed,kind):
    m,plan,allowed=make(seed,kind);path=root/"ledger.db";barrier=root/"start"
    db=init(path,m);db.close()
    fail={"precommit":"state","postcommit":"commit"}.get(kind)
    procs=[]
    try:
        for i,ops in enumerate(plan):
            procs.append(subprocess.Popen([sys.executable,"-m","tools.x633_concurrent_obligations","child",str(path),str(barrier),encode([(d,astuple(e)) for d,e in ops]),fail if i==0 and fail else ""],stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True))
        barrier.touch()
        logs=[p.communicate(timeout=12) for p in procs]
        expected_rc=[73 if i==0 and fail else 0 for i in range(4)]
        ok=[p.returncode for p in procs]==expected_rc
        if not ok:raise RuntimeError([(p.returncode,s[-300:]) for p,(_,s) in zip(procs,logs)])
    finally:
        for p in procs:
            if p.poll() is None:p.kill();p.communicate()
    db=connect(path)
    required=set(allowed)
    if fail=="state":required.remove(plan[0][-1][0])
    deliveries=full_audit(db,m,allowed,required)
    if deliveries is None:raise ValueError("pre-retry audit failed")
    acknowledgements=0;conflicts=0
    for i,(stdout,_) in enumerate(logs):
        rows=[json.loads(l) for l in stdout.splitlines()]
        expected=plan[i][:3] if i==0 and fail else plan[i]
        ok &= [(d,Event(*e)) for d,e,_,_ in rows]==expected
        for d,raw,label,r in rows:
            e=Event(*raw);winner=deliveries.get(d)
            if label=="conflict":
                ok &= winner is not None and winner[0]!=e and r is None;conflicts+=1
            else:
                ok &= label=="receipt" and winner is not None and winner[0]==e and encode(winner[1])==encode(r);acknowledgements+=1
    recovered=0
    if fail:
        d,e=plan[0][-1]
        ok &= (d in deliveries)==(fail=="commit")
        r,w=append(db,d,e,"index")
        ok &= w==int(fail!="commit")
        if fail=="commit":ok &= r==deliveries[d][1]
        recovered=1
    deliveries=full_audit(db,m,allowed,allowed)
    ok &= deliveries is not None and set(deliveries)==set(allowed) and conflicts==2
    if deliveries is None:raise ValueError("post-retry audit failed")
    for d,(e,r) in deliveries.items():
        ok &= append(db,d,e,"index")== (r,0)
    ok &= full_audit(db,m,allowed,allowed)==deliveries
    db.close()
    return dict(ok=bool(ok),committed=len(deliveries),acks=acknowledgements,conflicts=conflicts,recovered=recovered,replays=len(deliveries))

def mutations(root):
    m,plan,allowed=make(197,"revision")
    # Sequential control: choose first collision, otherwise execute planned IDs once.
    db=init(root/"mutation.db",m)
    seen=set()
    for ops in plan:
        for d,e in ops:
            if d not in seen:append(db,d,e,"index");seen.add(d)
    assert full_audit(db,m,allowed,allowed) is not None
    sqls=["UPDATE state SET rev=rev+1 WHERE task=1","UPDATE state SET value=value+1 WHERE task=1",
          "UPDATE state SET done=1-done WHERE task=1","DELETE FROM state WHERE task=1",
          "INSERT INTO state VALUES(999,0,0,0)","UPDATE initial SET value=value+1 WHERE task=0",
          "UPDATE journal SET payload='[]' WHERE delivery='shared'","UPDATE journal SET receipt='[]' WHERE delivery='shared'",
          "DELETE FROM journal WHERE delivery='shared'"]
    rejected=0
    for sql in sqls:
        db.execute("BEGIN");db.execute(sql)
        rejected+=full_audit(db,m,allowed,allowed) is None
        db.execute("ROLLBACK")
    db.close();return rejected

def main():
    start=time.monotonic();c=cpu();results=[]
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp)
        for seed in (43,83,137):
            for kind in ("normal","revision","precommit","postcommit"):
                p=root/f"{seed}-{kind}";p.mkdir()
                results.append(dict(seed=seed,kind=kind,**scenario(p,seed,kind)))
        rejected=mutations(root)
    sums=Counter()
    for r in results:
        sums.update({k:r[k] for k in ("ok","committed","acks","conflicts","recovered","replays")})
    gates=[len(results)==12,sums["ok"]==12,sums["recovered"]==6,sums["conflicts"]==24,sums["replays"]==sums["committed"] and sums["committed"]==120,rejected==9]
    out=dict(gates=gates,cases=results,totals=dict(sums),mutation_controls=rejected,cpu_s=cpu()-c,wall_s=time.monotonic()-start,parent_peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,child_peak_rss_kib=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
    out["admission"]="SYNTHETIC_ONLY" if all(gates) and out["cpu_s"]<=60 and out["wall_s"]<=120 else "HOLD"
    print(json.dumps(out,indent=2))

if __name__=="__main__":
    if len(sys.argv)>1:
        _,_,path,barrier,ops,fail=sys.argv
        child(path,barrier,ops,fail)
    else:main()
