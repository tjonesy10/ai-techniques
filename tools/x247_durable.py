"""Local current/history state machine with independently attested root and atomic publication."""
import argparse,collections,copy,json,os,resource,sqlite3,time
from pathlib import Path
from tools.x244_scope_projection import ScopeProjection,canonical,sha

def open_db(path):
    db=sqlite3.connect(path,isolation_level=None,timeout=5)
    db.execute("PRAGMA journal_mode=WAL");db.execute("PRAGMA synchronous=FULL");return db
def init(path):
    db=open_db(path);db.executescript("""CREATE TABLE meta(gen INTEGER NOT NULL,root TEXT NOT NULL);
CREATE TABLE current(key TEXT PRIMARY KEY,gen INTEGER NOT NULL,cutoff TEXT NOT NULL,digest TEXT NOT NULL,req TEXT NOT NULL,complete INTEGER NOT NULL);
CREATE TABLE history(gen INTEGER NOT NULL,key TEXT NOT NULL,cutoff TEXT NOT NULL,digest TEXT NOT NULL,req TEXT NOT NULL,complete INTEGER NOT NULL,PRIMARY KEY(gen,key));
CREATE TABLE transitions(gen INTEGER PRIMARY KEY,root TEXT NOT NULL,token TEXT UNIQUE NOT NULL);
CREATE TABLE pubs(key TEXT NOT NULL,digest TEXT NOT NULL,req TEXT NOT NULL,first_gen INTEGER NOT NULL,root TEXT NOT NULL,PRIMARY KEY(key,digest));
""");db.execute("INSERT INTO meta VALUES(0,?)",(sha(canonical({})),));db.close()
def token(stage):return sha(canonical([stage["horizon"],stage["root"]]))
def authenticate(stage,att):
    expected=sha(canonical({"horizon":stage["horizon"],"descriptors":stage["descriptors"],"registry":stage["registry"]}))
    if stage["root"]!=att["root"] or expected!=att["root"] or stage["horizon"]!=att["horizon"]:raise ValueError("unattested root")
    return ScopeProjection(canonical(stage["envelopes"]),canonical(stage["registry"]),att["registry_root"])
def apply(path,stage,att,expected_gen,crash=None):
    authenticate(stage,att)
    db=open_db(path);db.execute("BEGIN IMMEDIATE")
    prior=db.execute("SELECT gen,root FROM transitions WHERE token=?",(token(stage),)).fetchone()
    if prior:
        db.execute("ROLLBACK");db.close();return "HISTORICAL_TRANSITION" if prior[1]==stage["root"] else "CONFLICT"
    gen,rt=db.execute("SELECT gen,root FROM meta").fetchone()
    if gen!=expected_gen:
        db.execute("ROLLBACK");db.close();return "STALE_TRANSITION"
    nextgen=gen+1
    old=set(r[0] for r in db.execute("SELECT key FROM current"))
    if old and old!=set(stage["descriptors"]):raise ValueError("task inventory changed")
    for k,d in sorted(stage["descriptors"].items()):
        row=(k,nextgen,d["cutoff"],d["digest"],d["request_id"],d["complete"])
        db.execute("INSERT INTO current VALUES(?,?,?,?,?,?) ON CONFLICT(key) DO UPDATE SET gen=excluded.gen,cutoff=excluded.cutoff,digest=excluded.digest,req=excluded.req,complete=excluded.complete",row)
        db.execute("INSERT INTO history VALUES(?,?,?,?,?,?)",(nextgen,k,*row[2:]))
    db.execute("UPDATE meta SET gen=?,root=?",(nextgen,stage["root"]));db.execute("INSERT INTO transitions VALUES(?,?,?)",(nextgen,stage["root"],token(stage)))
    if crash=="before":os._exit(81)
    db.execute("COMMIT")
    if crash=="after":os._exit(82)
    db.close();return "ADVANCED"
def publish(path,key,d,verified,crash=None):
    db=open_db(path);db.execute("BEGIN IMMEDIATE")
    gen,rt=db.execute("SELECT gen,root FROM meta").fetchone()
    cur=db.execute("SELECT digest,req,complete FROM current WHERE key=?",(key,)).fetchone()
    old=db.execute("SELECT req FROM pubs WHERE key=? AND digest=?",(key,d["digest"])).fetchone()
    match=cur==(d["digest"],d["request_id"],1) and verified
    if old:
        db.execute("ROLLBACK");db.close();return "CURRENT_REUSE" if match and old[0]==d["request_id"] else "STALE_HISTORICAL"
    if not match:
        db.execute("ROLLBACK");db.close();return "HOLD"
    db.execute("INSERT INTO pubs VALUES(?,?,?,?,?)",(key,d["digest"],d["request_id"],gen,rt))
    if crash=="before":os._exit(83)
    db.execute("COMMIT")
    if crash=="after":os._exit(84)
    db.close();return "PUBLISHED"
def snapshot(path):
    db=open_db(path)
    m=list(db.execute("SELECT gen,root FROM meta").fetchone())
    current=[list(r) for r in db.execute("""SELECT c.key,c.gen,c.cutoff,c.digest,c.req,c.complete,
    CASE WHEN c.complete=0 THEN 'HOLD' WHEN p.key IS NULL THEN 'PENDING' ELSE 'VERIFIED' END
    FROM current c LEFT JOIN pubs p ON p.key=c.key AND p.digest=c.digest AND p.req=c.req ORDER BY c.key""")]
    pubs=[list(r) for r in db.execute("SELECT * FROM pubs ORDER BY key,digest")]
    history=[list(r) for r in db.execute("SELECT * FROM history ORDER BY gen,key")]
    transitions=[list(r) for r in db.execute("SELECT * FROM transitions ORDER BY gen")];db.close()
    return {"meta":m,"current":current,"pubs":pubs,"history":history,"transitions":transitions}
def exit_child(fn):
    pid=os.fork()
    if pid==0:fn();os._exit(99)
    _,status=os.waitpid(pid,0);return os.waitstatus_to_exitcode(status)
def schedule(path,stages,att,fault):
    init(path);records=[];prev=None;exits=[]
    for i,(stage,trust) in enumerate(zip(stages,att)):
        gen=i+1;verified=authenticate(stage,trust)
        before=snapshot(path);cut=None
        if fault and fault[:2]==("root",gen):
            code=exit_child(lambda:apply(path,stage,trust,i,fault[2]));cut={"kind":"root","when":fault[2],"code":code,"state":snapshot(path)};exits.append(code)
        apply_result=apply(path,stage,trust,i)
        intermediate=snapshot(path);replay=apply(path,stage,trust,i)
        # Attempt a future valid stage with definitely stale CAS before its proper schedule.
        stale=None
        if i+1<len(stages):stale=apply(path,stages[i+1],att[i+1],i) # current generation i+1, stale expected i
        forged=copy.deepcopy(stage);forged["root"]="0"*64
        try:
            apply(path,forged,trust,gen)
            forged_rejected=False
        except ValueError:forged_rejected=True
        if not forged_rejected or snapshot(path)!=intermediate:raise ValueError("untrusted root changed state")
        old_calls={}
        if prev is not None:
            old_stage,old_trust=prev
            old_auth=authenticate(old_stage,old_trust)
            for key,d in sorted(old_stage["descriptors"].items()):
                proposal=old_stage["proposals"][key]
                if proposal is not None:
                    ok=old_auth.verify(old_stage["envelopes"][d["request_id"]]["request"],proposal)
                    old_calls[key]=publish(path,key,d,ok)
        calls={};fault_hit=False
        for key,d in sorted(stage["descriptors"].items()):
            proposal=stage["proposals"][key];req=stage["envelopes"][d["request_id"]]["request"]
            ok=proposal is not None and verified.verify(req,proposal)
            if fault and fault[:2]==("pub",gen) and ok and not fault_hit:
                # Crash only on a genuinely new revision receipt, not a reuse path.
                if not any(row[0]==key and row[1]==d["digest"] for row in snapshot(path)["pubs"]):
                    code=exit_child(lambda:publish(path,key,d,ok,fault[2]))
                    cut={"kind":"pub","when":fault[2],"key":key,"code":code,"state":snapshot(path)};exits.append(code);fault_hit=True
            calls[key]=publish(path,key,d,ok)
        if fault and fault[:2]==("pub",gen) and not fault_hit:raise ValueError("registered publication cut unavailable")
        records.append({"generation":gen,"before":before,"cut":cut,"apply_result":apply_result,"intermediate":intermediate,"replay":replay,"stale_transition":stale,"forged_rejected":forged_rejected,"old_calls":old_calls,"calls":calls,"after":snapshot(path)})
        prev=(stage,trust)
    return {"fault":list(fault) if fault else None,"records":records,"exits":exits}
def run(plan,att_path,expected_att_sha,outdir,out):
    t0=time.perf_counter();cpu=time.process_time();child0=resource.getrusage(resource.RUSAGE_CHILDREN)
    att_raw=att_path.read_bytes()
    if sha(att_raw)!=expected_att_sha:raise ValueError("untrusted attestation")
    stages=json.loads(plan.read_bytes());att=json.loads(att_raw)
    outdir.mkdir(parents=True,exist_ok=False)
    faults=[None]+[("root",g,w) for g in (1,2,3) for w in ("before","after")]+[("pub",g,w) for g in (1,2) for w in ("before","after")]
    result=[schedule(outdir/f"{i:02d}.sqlite",stages,att,f) for i,f in enumerate(faults)]
    raw=canonical(result);out.write_bytes(raw)
    child=resource.getrusage(resource.RUSAGE_CHILDREN)
    return {"schedules":len(result),"actual_exits":sum(len(r["exits"]) for r in result),"receipt_sha256":sha(raw),"db_bytes":sum(p.stat().st_size for p in outdir.iterdir() if p.is_file()),
            "wall_s":time.perf_counter()-t0,"parent_cpu_s":time.process_time()-cpu,"child_cpu_s":child.ru_utime-child0.ru_utime+child.ru_stime-child0.ru_stime,
            "peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("plan",type=Path);p.add_argument("attestation",type=Path);p.add_argument("root");p.add_argument("outdir",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    print(json.dumps(run(a.plan,a.attestation,a.root,a.outdir,a.output),sort_keys=True,indent=2))
