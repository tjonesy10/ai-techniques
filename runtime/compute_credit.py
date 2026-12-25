"""Local resource authority for fixed, trusted work-credit bounds.

No external spend or general exactly-once guarantee. The owner of a crashed
attempt must know the prior dispatcher is stopped before trying again.
"""
from dataclasses import dataclass
import hashlib,os,sqlite3
from contextlib import closing
from pathlib import Path

@dataclass(frozen=True)
class Job:
    id:str
    team:str
    payload:str
    units:int
    def __post_init__(self):
        if not self.id or self.team not in ("A","B") or type(self.units) is not int or self.units<=0:
            raise ValueError("invalid job")

def connect(path):
    db=sqlite3.connect(path,timeout=10,isolation_level=None)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA busy_timeout=10000")
    return db

def initialize(path,caps,jobs):
    if len(caps)!=3 or any(type(x) is not int or x<=0 for x in caps):raise ValueError("invalid caps")
    with closing(connect(path)) as db:
        db.executescript("""
        CREATE TABLE limits(root INTEGER NOT NULL,a INTEGER NOT NULL,b INTEGER NOT NULL);
        CREATE TABLE job(id TEXT PRIMARY KEY,team TEXT NOT NULL,payload TEXT NOT NULL,units INTEGER NOT NULL);
        CREATE TABLE attempt(id INTEGER PRIMARY KEY,job TEXT NOT NULL REFERENCES job(id),charge INTEGER NOT NULL CHECK(charge>=0));
        CREATE TABLE worker(attempt INTEGER PRIMARY KEY REFERENCES attempt(id),units INTEGER NOT NULL,result TEXT);
        CREATE TABLE published(job TEXT PRIMARY KEY REFERENCES job(id),attempt INTEGER UNIQUE NOT NULL REFERENCES worker(attempt),result TEXT NOT NULL);
        """)
        db.execute("INSERT INTO limits VALUES(?,?,?)",caps)
        db.executemany("INSERT INTO job VALUES(?,?,?,?)",[(j.id,j.team,j.payload,j.units) for j in jobs])

def registered(db,j):
    row=db.execute("SELECT id,team,payload,units FROM job WHERE id=?",(j.id,)).fetchone()
    if row!=(j.id,j.team,j.payload,j.units):raise ValueError("unregistered or changed job binding")

def enough(db,j):
    root,a,b=db.execute("SELECT root,a,b FROM limits").fetchone()
    used,team=db.execute("SELECT COALESCE(SUM(charge),0),COALESCE(SUM(CASE WHEN job.team=? THEN charge ELSE 0 END),0) FROM attempt JOIN job ON job.id=attempt.job",(j.team,)).fetchone()
    return used+j.units<=root and team+j.units<=(a if j.team=="A" else b)

def crash(point,wanted):
    if point==wanted:os._exit(91)

def work(payload,units):
    val=payload.encode("utf-8")
    for _ in range(units*128):val=hashlib.sha256(val).digest()
    return val.hex()

def publish(db,j,attempt,post):
    db.execute("BEGIN IMMEDIATE")
    try:
        registered(db,j)
        prior=db.execute("SELECT result FROM published WHERE job=?",(j.id,)).fetchone()
        if prior:
            db.execute("COMMIT");return prior[0]
        row=db.execute("SELECT attempt.job,attempt.charge,worker.units,worker.result FROM worker JOIN attempt ON attempt.id=worker.attempt WHERE worker.attempt=?",(attempt,)).fetchone()
        if row is None or row[0]!=j.id or row[2]!=j.units or row[3] is None or row[1]!=(0 if post else j.units):raise ValueError("unbound or incomplete receipt")
        if post:db.execute("UPDATE attempt SET charge=? WHERE id=?",(j.units,attempt))
        db.execute("INSERT INTO published VALUES(?,?,?)",(j.id,attempt,row[3]))
        db.execute("COMMIT");return row[3]
    except BaseException:
        if db.in_transaction:db.execute("ROLLBACK")
        raise

def submit(path,j,policy="reconcile",fault=None,barrier=None,work_fn=work):
    if policy not in ("post","reserve","reconcile"):raise ValueError("policy")
    with closing(connect(path)) as db:
        registered(db,j)
        prev=db.execute("SELECT result FROM published WHERE job=?",(j.id,)).fetchone()
        if prev:return {"state":"published","result":prev[0]}
        if policy=="reconcile":
            row=db.execute("SELECT worker.attempt FROM worker JOIN attempt ON attempt.id=worker.attempt WHERE attempt.job=? AND worker.result IS NOT NULL ORDER BY worker.attempt LIMIT 1",(j.id,)).fetchone()
            if row:
                value=publish(db,j,row[0],False)
                return {"state":"recovered","result":value}
        if policy=="post":
            permitted=enough(db,j)
            if barrier is not None:barrier.wait(timeout=5)
            if not permitted:return {"state":"held"}
            # Deliberately stale snapshot: unsafe comparator.
            attempt=db.execute("INSERT INTO attempt(job,charge) VALUES(?,0)",(j.id,)).lastrowid
        else:
            if barrier is not None:barrier.wait(timeout=5)
            db.execute("BEGIN IMMEDIATE")
            try:
                registered(db,j)
                if not enough(db,j):
                    db.execute("ROLLBACK");return {"state":"held"}
                attempt=db.execute("INSERT INTO attempt(job,charge) VALUES(?,?)",(j.id,j.units)).lastrowid
                db.execute("COMMIT")
            except BaseException:
                if db.in_transaction:db.execute("ROLLBACK")
                raise
        crash("reserved",fault)
        db.execute("INSERT INTO worker(attempt,units) VALUES(?,?)",(attempt,j.units))
        value=work_fn(j.payload,j.units)
        crash("computed",fault)
        db.execute("UPDATE worker SET result=? WHERE attempt=?",(value,attempt))
        crash("receipt",fault)
        result=publish(db,j,attempt,policy=="post")
        crash("published",fault)
        return {"state":"new","result":result}

def snapshot(path):
    with closing(connect(path)) as db:
        return {
            "limits":list(db.execute("SELECT root,a,b FROM limits").fetchone()),
            "jobs":[list(r) for r in db.execute("SELECT id,team,payload,units FROM job ORDER BY id")],
            "attempts":[list(r) for r in db.execute("SELECT id,job,charge FROM attempt ORDER BY id")],
            "workers":[list(r) for r in db.execute("SELECT attempt,units,result FROM worker ORDER BY attempt")],
            "published":[list(r) for r in db.execute("SELECT job,attempt,result FROM published ORDER BY job")],
        }
