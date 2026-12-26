"""Local durable evidence board. The caller is a trusted source/reviewer adapter."""
from __future__ import annotations
import hashlib
import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS stages(stage INTEGER PRIMARY KEY, cap INTEGER NOT NULL CHECK(cap>=0), used INTEGER NOT NULL DEFAULT 0 CHECK(used>=0 AND used<=cap));
CREATE TABLE IF NOT EXISTS cases(case_id TEXT PRIMARY KEY, goal INTEGER NOT NULL, revision INTEGER NOT NULL, claim TEXT NOT NULL, expected TEXT NOT NULL, observed TEXT, available INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS snapshots(case_id TEXT, goal INTEGER, revision INTEGER, claim TEXT NOT NULL, expected TEXT NOT NULL, observed TEXT, available INTEGER NOT NULL, PRIMARY KEY(case_id,goal,revision));
CREATE TABLE IF NOT EXISTS proposals(case_id TEXT, goal INTEGER, revision INTEGER, expected TEXT, model TEXT NOT NULL, receipt TEXT NOT NULL, verdict INTEGER NOT NULL CHECK(verdict BETWEEN 0 AND 2), confidence REAL NOT NULL CHECK(confidence BETWEEN 0 AND 1), PRIMARY KEY(case_id,goal,revision));
CREATE TABLE IF NOT EXISTS requests(case_id TEXT, goal INTEGER, revision INTEGER, expected TEXT NOT NULL, PRIMARY KEY(case_id,goal,revision));
CREATE TABLE IF NOT EXISTS reviews(case_id TEXT, goal INTEGER, revision INTEGER, expected TEXT NOT NULL, stage INTEGER NOT NULL, verdict INTEGER NOT NULL CHECK(verdict BETWEEN 0 AND 2), reviewer TEXT NOT NULL, PRIMARY KEY(case_id,goal,revision), FOREIGN KEY(stage) REFERENCES stages(stage));
CREATE TABLE IF NOT EXISTS publications(case_id TEXT, goal INTEGER, revision INTEGER, expected TEXT NOT NULL, verdict INTEGER NOT NULL CHECK(verdict IN (0,1)), PRIMARY KEY(case_id,goal,revision), FOREIGN KEY(case_id,goal,revision) REFERENCES reviews(case_id,goal,revision));
CREATE TABLE IF NOT EXISTS receipts(event_id TEXT PRIMARY KEY, payload_hash TEXT NOT NULL, outcome TEXT NOT NULL);
"""
TABLES = ("cases","snapshots","proposals","requests","reviews","publications","stages","receipts")
def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
def digest(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()
def connect(path):
    db=sqlite3.connect(path,timeout=5,isolation_level=None)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA synchronous=FULL")
    return db
def initialize(path):
    with closing(connect(path)) as db:
        db.executescript(SCHEMA)
def current(db,case):
    return db.execute("SELECT goal,revision,claim,expected,observed,available FROM cases WHERE case_id=?",(case,)).fetchone()
def valid_hash(x):
    return isinstance(x,str) and len(x)==64 and all(c in "0123456789abcdef" for c in x)
def stage_limit(db,e):
    stage,cap=e["stage"],e["cap"]
    if type(stage) is not int or type(cap) is not int or stage<=0 or cap<0:return "invalid"
    old=db.execute("SELECT cap FROM stages WHERE stage=?",(stage,)).fetchone()
    if old is not None:return "already-registered" if old==(cap,) else "stage-conflict"
    db.execute("INSERT INTO stages(stage,cap) VALUES(?,?)",(stage,cap))
    return "registered"
def observe(db,e):
    case,goal,revision,claim,expected,observed=(e[k] for k in ("case","goal","revision","claim","expected","observed"))
    if type(goal) is not int or type(revision) is not int or min(goal,revision)<=0 or not valid_hash(claim) or not valid_hash(expected) or (observed is not None and not valid_hash(observed)):
        return "invalid"
    old=current(db,case);available=int(observed==expected)
    if old:
        g,r,c,x,o,a=old
        if goal<g or revision<r:return "stale"
        if (goal,revision)==(g,r):
            if (claim,expected)!=(c,x):return "scope-conflict"
            if a:return "already-verified" if available else "verified-source-protected"
            if not available:return "still-unavailable"
        elif revision<=r or (goal>g+1 or revision>r+1):
            return "scope-conflict"
    values=(case,goal,revision,claim,expected,observed,available)
    db.execute("INSERT OR REPLACE INTO cases VALUES(?,?,?,?,?,?,?)",values)
    db.execute("INSERT INTO snapshots VALUES(?,?,?,?,?,?,?) ON CONFLICT(case_id,goal,revision) DO UPDATE SET observed=excluded.observed,available=excluded.available",values)
    return "observed-verified" if available else "observed-unavailable"
def action(db,e):
    op=e["op"]
    if op=="budget": return stage_limit(db,e)
    if op=="observe": return observe(db,e)
    case,goal,revision,expected=(e[k] for k in ("case","goal","revision","expected"))
    s=current(db,case)
    if s is None:return "unknown-case"
    if (goal,revision)!=(s[0],s[1]):return "stale"
    if expected!=s[3]:return "scope-conflict"
    key=(case,goal,revision)
    if op=="request":
        if s[5]:return "not-needed"
        x=db.execute("INSERT OR IGNORE INTO requests VALUES(?,?,?,?)",(*key,expected))
        return "requested" if x.rowcount else "already-requested"
    if not s[5]:return "unavailable"
    if op=="propose":
        v=e["verdict"];confidence=e["confidence"]
        if type(v) is not int or v not in (0,1,2) or type(confidence) not in (int,float) or not 0<=confidence<=1 or not valid_hash(e["model"]) or not valid_hash(e["receipt"]):return "invalid"
        row=(*key,expected,e["model"],e["receipt"],v,confidence)
        old=db.execute("SELECT * FROM proposals WHERE case_id=? AND goal=? AND revision=?",key).fetchone()
        if old:return "already-proposed" if old==row else "proposal-conflict"
        db.execute("INSERT INTO proposals VALUES(?,?,?,?,?,?,?,?)",row);return "proposed"
    if op=="review":
        stage,v,reviewer=e["stage"],e["verdict"],e["reviewer"]
        if type(v) is not int or v not in (0,1,2) or not reviewer or stage!=revision:return "invalid"
        row=(*key,expected,stage,v,reviewer)
        old=db.execute("SELECT * FROM reviews WHERE case_id=? AND goal=? AND revision=?",key).fetchone()
        if old:return "already-reviewed" if old==row else "review-conflict"
        taken=db.execute("UPDATE stages SET used=used+1 WHERE stage=? AND used<cap",(stage,))
        if not taken.rowcount:return "budget-exhausted"
        db.execute("INSERT INTO reviews VALUES(?,?,?,?,?,?,?)",row)
        return "reviewed"
    if op=="publish":
        r=db.execute("SELECT expected,verdict FROM reviews WHERE case_id=? AND goal=? AND revision=?",key).fetchone()
        if r is None:return "unreviewed"
        if r[0]!=expected:return "scope-conflict"
        if r[1]==2:return "insufficient"
        x=db.execute("INSERT OR IGNORE INTO publications VALUES(?,?,?,?,?)",(*key,expected,r[1]))
        return "published" if x.rowcount else "already-published"
    return "invalid-op"
def dispatch(path,event_id,event,crash=None):
    """One atomic transition and receipt. Replay acknowledges the original event, not current truth."""
    h=digest(event)
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        r=db.execute("SELECT payload_hash,outcome FROM receipts WHERE event_id=?",(event_id,)).fetchone()
        if r:
            db.commit()
            return {"outcome":r[1] if r[0]==h else "event-conflict","replay":r[0]==h}
        result=action(db,event)
        db.execute("INSERT INTO receipts VALUES(?,?,?)",(event_id,h,result))
        if crash=="before":os._exit(73)
        db.commit()
        if crash=="after":os._exit(74)
        return {"outcome":result,"replay":False}
def projection(path):
    with closing(connect(path)) as db:
        result=[]
        for row in db.execute("""SELECT c.case_id,c.goal,c.revision,c.claim,c.expected,c.observed,c.available,r.verdict,p.verdict
        FROM cases c LEFT JOIN reviews r ON (c.case_id,c.goal,c.revision,c.expected)=(r.case_id,r.goal,r.revision,r.expected)
        LEFT JOIN publications p ON (c.case_id,c.goal,c.revision,c.expected)=(p.case_id,p.goal,p.revision,p.expected)
        ORDER BY c.case_id"""):
            case,g,rev,claim,expected,observed,available,review,pub=row
            state="unavailable" if not available else "unreviewed" if review is None else "insufficient" if review==2 else "reviewed" if pub is None else "published"
            result.append([case,g,rev,claim,expected,observed,available,review,pub,state])
        return result
def dump(path):
    with closing(connect(path)) as db:
        return {table:[list(r) for r in db.execute(f"SELECT * FROM {table} ORDER BY "+",".join(str(i+1) for i in range(len(db.execute(f'PRAGMA table_info({table})').fetchall()))))] for table in TABLES}
