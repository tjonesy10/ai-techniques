"""Durable local publication under independent current scope digest authority."""
from __future__ import annotations
import argparse,collections,copy,hashlib,json,os,resource,sqlite3,time
from pathlib import Path
from decimal import Decimal
from tools.x244_scope_projection import ScopeProjection,canonical,sha

NORMAL=("unchanged","unrelated","value","same_value_revision","missing","conflict","revoked","publish_then_update","stale_cas","toctou")
CRASH=("before_commit","before_commit_then_update","after_commit_then_update")
MODES=("cached","epoch","scope")
def logical(e):
    req=e["request"]
    return sha(canonical({k:req[k] for k in ("cik","accn","filed","start","end","roles")}))
def state(e):
    roles=e["request"]["roles"]
    complete=all(len({r["value"] for r in e["roles"][role]})==1 for role in roles)
    return [sha(canonical(e)),int(complete)]
def root(mapping):return sha(canonical(mapping))
def dbopen(path):
    db=sqlite3.connect(path,timeout=5,isolation_level=None)
    db.execute("PRAGMA journal_mode=WAL");db.execute("PRAGMA synchronous=FULL")
    return db
def create(path,mapping):
    db=dbopen(path)
    db.executescript("""CREATE TABLE meta(generation INT NOT NULL,root TEXT NOT NULL);
CREATE TABLE leaf(key TEXT PRIMARY KEY,digest TEXT NOT NULL,active INT NOT NULL);
CREATE TABLE journal(generation INT PRIMARY KEY,old_root TEXT,new_root TEXT,scope_key TEXT,old_digest TEXT,new_digest TEXT,active INT);
CREATE TABLE receipts(intent TEXT PRIMARY KEY,key TEXT NOT NULL,digest TEXT NOT NULL,generation INT NOT NULL,root TEXT NOT NULL);
CREATE TABLE effects(intent TEXT PRIMARY KEY,key TEXT NOT NULL,digest TEXT NOT NULL,generation INT NOT NULL,root TEXT NOT NULL);
""")
    db.execute("BEGIN IMMEDIATE")
    db.executemany("INSERT INTO leaf VALUES(?,?,?)",[(k,*v) for k,v in mapping.items()])
    db.execute("INSERT INTO meta VALUES(0,?)",(root(mapping),));db.execute("COMMIT");db.close()
def current(db):
    return {k:[d,a] for k,d,a in db.execute("SELECT key,digest,active FROM leaf ORDER BY key")}
def transition(path,expected,key,new):
    # Separate SQLite connection. Reject stale writers before any new journal or leaf write.
    db=dbopen(path);db.execute("BEGIN IMMEDIATE")
    gen,prior=db.execute("SELECT generation,root FROM meta").fetchone()
    if gen!=expected:db.execute("ROLLBACK");db.close();return False
    mapping=current(db);assert root(mapping)==prior
    old=mapping.get(key)
    if new is None:
        db.execute("DELETE FROM leaf WHERE key=?",(key,));mapping.pop(key,None)
    else:
        db.execute("INSERT INTO leaf VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET digest=excluded.digest,active=excluded.active",(key,*new));mapping[key]=new
    newroot=root(mapping)
    db.execute("UPDATE meta SET generation=?,root=?",(gen+1,newroot));db.execute("INSERT INTO journal VALUES(?,?,?,?,?,?,?)",(gen+1,prior,newroot,key,old[0] if old else None,new[0] if new else None,new[1] if new else None))
    db.execute("COMMIT");db.close();return True
def publish(path,mode,intent,key,digest,verified,preflight_gen,crash=None):
    db=dbopen(path);db.execute("BEGIN IMMEDIATE")
    existing=db.execute("SELECT key,digest,generation,root FROM receipts WHERE intent=?",(intent,)).fetchone()
    if existing:
        db.execute("ROLLBACK");db.close()
        return "HISTORICAL" if existing[:2]==(key,digest) else "CONFLICT"
    gen,rt=db.execute("SELECT generation,root FROM meta").fetchone()
    leaf=db.execute("SELECT digest,active FROM leaf WHERE key=?",(key,)).fetchone()
    ok=bool(verified)
    if mode in ("epoch","scope"):ok=ok and leaf==(digest,1)
    if mode=="epoch":ok=ok and gen==preflight_gen
    if not ok:db.execute("ROLLBACK");db.close();return "HOLD"
    row=(intent,key,digest,gen,rt)
    db.execute("INSERT INTO effects VALUES(?,?,?,?,?)",row)
    db.execute("INSERT INTO receipts VALUES(?,?,?,?,?)",row)
    if crash=="before":os._exit(71)
    db.execute("COMMIT")
    if crash=="after":os._exit(72)
    db.close();return "PUBLISHED"
def change(e,kind):
    if kind=="revoked":return None
    e=copy.deepcopy(e)
    req=e["request"];req["snapshot"]=sha(canonical(["synthetic-source-revision",req["snapshot"],kind]))
    rid={k:v for k,v in req.items() if k!="id"};req["id"]=sha(canonical(rid))
    for rows in e["roles"].values():
        for row in rows:row["snapshot"]=req["snapshot"]
    role=next(k for k,v in sorted(e["roles"].items()) if v)
    if kind=="value":e["roles"][role][0]["value"]=format(Decimal(e["roles"][role][0]["value"])+1,"f")
    if kind=="missing":e["roles"][role]=[]
    if kind=="conflict":
        other=copy.deepcopy(e["roles"][role][0]);other["value"]=format(Decimal(other["value"])+1,"f");other["id"]+="_synthetic_conflict";other["ordinal"]+=1000000;e["roles"][role].append(other)
    return state(e)
def inspect(path):
    db=dbopen(path)
    read=lambda table:[list(r) for r in db.execute(f"SELECT * FROM {table} ORDER BY 1")]
    out={"meta":read("meta"),"leaf":read("leaf"),"journal":read("journal"),"receipts":read("receipts"),"effects":read("effects")}
    db.close();return out
def one(path,mapping,envs,key,other,mode,scenario):
    create(path,mapping);digest=mapping[key][0];intent=sha(canonical([key,digest,"publication"]))
    preflight=0;transitions=[];calls=[];exit_code=None
    def upd(target,kind,expected):
        new=change(envs[target],kind);ok=transition(path,expected,target,new)
        transitions.append({"key":target,"kind":kind,"expected":expected,"new":new,"committed":ok})
    def call():calls.append(publish(path,mode,intent,key,digest,True,preflight))
    def crash(when):
        nonlocal exit_code
        pid=os.fork()
        if pid==0:
            publish(path,mode,intent,key,digest,True,preflight,when);os._exit(99)
        _,status=os.waitpid(pid,0);exit_code=os.waitstatus_to_exitcode(status)
    if scenario=="unchanged":call()
    elif scenario=="unrelated":upd(other,"value",0);call()
    elif scenario in ("value","same_value_revision","missing","conflict","revoked"):
        upd(key,scenario,0);call()
    elif scenario=="publish_then_update":call();upd(key,"value",0);call()
    elif scenario=="stale_cas":
        upd(other,"value",0);upd(key,"value",0);call()
    elif scenario=="toctou":
        # The worker has already captured preflight generation 0; actual separate authority connection commits generation 1.
        upd(key,"value",0);call()
    elif scenario=="before_commit":crash("before");call()
    elif scenario=="before_commit_then_update":crash("before");upd(key,"value",0);call()
    elif scenario=="after_commit_then_update":crash("after");upd(key,"value",0);call()
    else:raise ValueError(scenario)
    return {"key":key,"mode":mode,"scenario":scenario,"intent":intent,"expected_digest":digest,"transitions":transitions,"calls":calls,"exit_code":exit_code,"db":inspect(path)}
def run(bundle_path,registry_path,root_digest,receipt_path,outdir,out):
    t0=time.perf_counter();cpu0=time.process_time();child0=resource.getrusage(resource.RUSAGE_CHILDREN)
    bb=bundle_path.read_bytes();rb=registry_path.read_bytes()
    auth=ScopeProjection(bb,rb,root_digest);bundle=json.loads(bb);registry=json.loads(rb)
    tape=json.loads(receipt_path.read_text())["receipts"]
    valid=[r for r in tape if r["decisions"]["complete"]]
    assert len(valid)==31 and all(auth.verify(e["request"],e["proposal"]) for e in valid)
    envs={logical(e):e for e in bundle.values()};mapping={k:state(e) for k,e in envs.items()}
    assert len(mapping)==len(bundle) and all(d[0]==registry[envs[k]["request"]["id"]] for k,d in mapping.items())
    keys=sorted(logical(bundle[e["request"]["id"]]) for e in valid);token=keys[0];other=keys[-1]
    outdir.mkdir(parents=True,exist_ok=False)
    cases=[];case_time=collections.defaultdict(float)
    for mode in MODES:
        for key in keys:
            other=next(k for k in keys if k!=key)
            scenarios=NORMAL+CRASH if key in keys[:8] else NORMAL
            for scenario in scenarios:
                start=time.perf_counter();cases.append(one(outdir/f"{len(cases):04d}.sqlite",mapping,envs,key,other,mode,scenario));case_time[mode]+=time.perf_counter()-start
    raw=canonical({"initial":mapping,"cases":cases});out.write_bytes(raw)
    print(json.dumps({"cases":len(cases),"normal_cases":sum(x["exit_code"] is None for x in cases),"process_exits":sum(x["exit_code"] is not None for x in cases),
        "receipt_sha256":sha(raw),"db_bytes":sum(p.stat().st_size for p in outdir.iterdir() if p.is_file()),
        "wall_s":time.perf_counter()-t0,"cpu_s":time.process_time()-cpu0,"child_cpu_s":sum((resource.getrusage(resource.RUSAGE_CHILDREN).ru_utime-child0.ru_utime,resource.getrusage(resource.RUSAGE_CHILDREN).ru_stime-child0.ru_stime)),"mode_wall_s":dict(case_time),"peak_rss_kib":resource.getrusage(resource.RUSAGE_SELF).ru_maxrss},sort_keys=True,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("bundle",type=Path);p.add_argument("registry",type=Path);p.add_argument("root");p.add_argument("receipts",type=Path);p.add_argument("outdir",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    run(a.bundle,a.registry,a.root,a.receipts,a.outdir,a.output)
