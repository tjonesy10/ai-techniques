"""Measured-operation permits for a cooperating local, resumable subset worker.

One outstanding permit per job; only the dispatcher may abandon it after
confirming that its worker has stopped. No provider or untrusted plugin API.
"""
import json
import os
import sqlite3
from contextlib import closing

POLICIES = {"whole-retain":1024,"whole-settle":1024,"chunk32":32,"chunk128":128}

def connect(path):
    db=sqlite3.connect(path,timeout=10,isolation_level=None)
    db.execute("PRAGMA foreign_keys=ON")
    return db

def initialize(path,jobs,root=6000,team=3600):
    with closing(connect(path)) as db:
        db.executescript("""
        CREATE TABLE limits(root INTEGER, team INTEGER);
        CREATE TABLE jobs(id TEXT PRIMARY KEY,team TEXT CHECK(team IN ('A','B')),
            weights TEXT,target INTEGER,cursor INTEGER DEFAULT 0,result TEXT);
        CREATE TABLE permits(seq INTEGER PRIMARY KEY,job TEXT REFERENCES jobs(id),
            start INTEGER,quota INTEGER,charge INTEGER,state TEXT,used INTEGER,result TEXT);
        CREATE UNIQUE INDEX one_pending ON permits(job) WHERE state='pending';
        """)
        db.execute("INSERT INTO limits VALUES(?,?)",(root,team))
        db.executemany("INSERT INTO jobs(id,team,weights,target) VALUES(?,?,?,?)",
          [(j["id"],j["team"],json.dumps(j["weights"]),j["target"]) for j in jobs])

def reserve(db,job,policy):
    if policy not in POLICIES:raise ValueError("policy")
    db.execute("BEGIN IMMEDIATE")
    try:
        t,w,target,start,result=db.execute("SELECT team,weights,target,cursor,result FROM jobs WHERE id=?",(job,)).fetchone()
        if result is not None or db.execute("SELECT 1 FROM permits WHERE job=? AND state='pending'",(job,)).fetchone():
            db.execute("ROLLBACK");return None
        root,team=db.execute("SELECT root,team FROM limits").fetchone()
        rc,tc=db.execute("SELECT COALESCE(SUM(charge),0),COALESCE(SUM(CASE WHEN jobs.team=? THEN charge ELSE 0 END),0) FROM permits JOIN jobs ON jobs.id=permits.job",(t,)).fetchone()
        remaining=min(root-rc,team-tc,1024-start)
        quota=min(POLICIES[policy],1024-start)
        if policy.startswith("chunk"):quota=min(quota,remaining)
        if quota<=0 or quota>remaining:
            db.execute("ROLLBACK");return None
        seq=db.execute("INSERT INTO permits(job,start,quota,charge,state) VALUES(?,?,?,?,'pending')",(job,start,quota,quota)).lastrowid
        db.execute("COMMIT")
        return seq,json.loads(w),target,start,quota
    except BaseException:
        if db.in_transaction:db.execute("ROLLBACK")
        raise

def search(weights,target,start,quota):
    for mask in range(start,start+quota):
        if sum(w for i,w in enumerate(weights) if mask & (1<<i))==target:
            return mask-start+1,str(mask)
    return quota,"unsat" if start+quota==1024 else None

def settle(db,job,seq,used,result,policy):
    db.execute("BEGIN IMMEDIATE")
    try:
        row=db.execute("SELECT job,start,quota,state FROM permits WHERE seq=?",(seq,)).fetchone()
        if row is None or row[0]!=job or row[3]!="pending" or type(used)!=int or not 0<used<=row[2]:raise ValueError("bad receipt")
        start,quota=row[1:3]
        # Trusted worker supplies the cursor/count; checks enforce structural bounds.
        if result is None and (used!=quota or start+used>=1024):raise ValueError("incomplete receipt")
        if result=="unsat" and start+used!=1024:raise ValueError("incomplete exhaustion")
        if result not in (None,"unsat") and result!=str(start+used-1):raise ValueError("misbound mask")
        if db.execute("SELECT cursor,result FROM jobs WHERE id=?",(job,)).fetchone()!=(start,None):raise ValueError("stale cursor")
        db.execute("UPDATE permits SET used=?,result=?,charge=?,state='settled' WHERE seq=?",
                   (used,result,quota if policy=="whole-retain" else used,seq))
        db.execute("UPDATE jobs SET cursor=?,result=? WHERE id=?",(start+used,result,job))
        db.execute("COMMIT")
    except BaseException:
        if db.in_transaction:db.execute("ROLLBACK")
        raise

def step(path,job,policy,fault=None):
    with closing(connect(path)) as db:
        permit=reserve(db,job,policy)
        if permit is None:return None
        seq,w,t,start,quota=permit
        if fault=="reserve":
            print(json.dumps({"seq":seq,"actual":0,"fault":fault}),flush=True);os._exit(91)
        used,result=search(w,t,start,quota)
        if fault=="compute":
            print(json.dumps({"seq":seq,"actual":used,"fault":fault}),flush=True);os._exit(91)
        settle(db,job,seq,used,result,policy)
        return used,result

def abandon_stopped(path,job):
    """Caller has positively confirmed the old worker exited."""
    with closing(connect(path)) as db:
        n=db.execute("UPDATE permits SET state='abandoned' WHERE job=? AND state='pending'",(job,)).rowcount
        if n!=1:raise ValueError("no unique stopped permit")

def snapshot(path):
    with closing(connect(path)) as db:
        return {"jobs":[list(r) for r in db.execute("SELECT id,team,weights,target,cursor,result FROM jobs ORDER BY id")],
                "permits":[list(r) for r in db.execute("SELECT seq,job,start,quota,charge,state,used,result FROM permits ORDER BY seq")]}
