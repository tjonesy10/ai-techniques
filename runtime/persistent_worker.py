"""Integrated local persistent analytics worker; typed synthetic fixture only."""
import argparse
import hashlib
import json
import os
import sqlite3
import subprocess
from pathlib import Path

def canon(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))
def hash_of(x):
    return hashlib.sha256(canon(x).encode()).hexdigest()
METRICS={"units":"SUM(units)", "amount":"SUM(amount)", "count":"COUNT(*)"}
SCOPES={"north","south"}
def connect(path):
    c=sqlite3.connect(path,isolation_level=None)
    c.execute("PRAGMA journal_mode=WAL")
    c.executescript("""
    CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, body TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS requirements(task TEXT, rev INTEGER, spec TEXT, PRIMARY KEY(task,rev,spec));
    CREATE TABLE IF NOT EXISTS source(version INTEGER PRIMARY KEY, digest TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS rows(site TEXT, units INTEGER, amount INTEGER);
    CREATE TABLE IF NOT EXISTS questions(task TEXT,rev INTEGER,reason TEXT,PRIMARY KEY(task,rev,reason));
    CREATE TABLE IF NOT EXISTS reports(task TEXT,rev INTEGER,source_rev INTEGER,plan TEXT,value INTEGER,
        receipt TEXT,PRIMARY KEY(task,rev,source_rev,plan));
    CREATE TABLE IF NOT EXISTS days(day INTEGER PRIMARY KEY,digest TEXT,result TEXT);
    """)
    return c

def ingest(c,e):
    body=canon(e)
    old=c.execute("SELECT body FROM events WHERE id=?",(e["id"],)).fetchone()
    if old:
        if old[0]!=body: raise ValueError("event conflict")
        return
    c.execute("INSERT INTO events VALUES(?,?)",(e["id"],body))
    if e["op"]=="source":
        if type(e["rev"]) is not int or e["rev"]<1: raise ValueError("revision")
        current=c.execute("SELECT MAX(version) FROM source").fetchone()[0] or 0
        if e["rev"]!=current+1: raise ValueError("source revision")
        if any(len(r)!=3 or r[0] not in SCOPES or any(type(x) is not int or x<0 for x in r[1:]) for r in e["rows"]):
            raise ValueError("source row")
        c.execute("INSERT INTO source VALUES(?,?)",(e["rev"],hash_of(e["rows"])))
        c.execute("DELETE FROM rows")
        c.executemany("INSERT INTO rows VALUES(?,?,?)",e["rows"])
    elif e["op"]=="require":
        if type(e["rev"]) is not int or e["rev"]<1 or not e["task"]:raise ValueError("requirement")
        if e["scope"] is not None and e["scope"] not in SCOPES:raise ValueError("scope")
        if e["metric"] not in METRICS:raise ValueError("metric")
        c.execute("INSERT OR IGNORE INTO requirements VALUES(?,?,?)",
                  (e["task"],e["rev"],canon([e["scope"],e["metric"]])))
    else: raise ValueError("unknown event")

def classify_python(specs,source):
    if len(specs)!=1:return ("hold","conflict")
    if specs[0][0] is None:return ("hold","missing_scope")
    if source is None:return ("hold","missing_source")
    return ("act",specs[0][0],specs[0][1],str(source))

def classify_batch(current,source,gate):
    """Send current projections to one trusted kernel; malformed reply rolls back the day."""
    if gate is None:return [classify_python(specs,source) for _,_,specs in current]
    envelope="".join((str(source) if source is not None else "?")+"\t"+",".join((scope or "?")+":"+metric for scope,metric in specs)+"\n" for _,_,specs in current)
    proc=subprocess.run([str(gate)],input=envelope,text=True,capture_output=True,check=True,timeout=5)
    replies=[tuple(line.split("\t")) for line in proc.stdout.splitlines()]
    if len(replies)!=len(current):raise ValueError("kernel reply cardinality")
    for (_,_,specs),reply in zip(current,replies):
        # The Rust binary is trusted, but a bad reply can never expand authority.
        if reply!=classify_python(specs,source):raise ValueError("kernel reply binding")
    return replies

def decide(c,task,rev,specs,source,classification=None):
    """Pure eligibility choice; an unresolved premise may never reach SQL."""
    classification=classification or classify_python(specs,source)
    if classification[0]=="act":
        return dict(task=task,rev=rev,decision="act",scope=classification[1],metric=classification[2],source_rev=source)
    reason=classification[1]
    created=c.execute("INSERT OR IGNORE INTO questions VALUES(?,?,?)",(task,rev,reason)).rowcount
    return dict(task=task,rev=rev,decision="ask" if created else "wait",reason=reason)

def execute(c,p):
    plan=canon([p["scope"],p["metric"]])
    key=(p["task"],p["rev"],p["source_rev"],plan)
    prior=c.execute("SELECT value,receipt FROM reports WHERE task=? AND rev=? AND source_rev=? AND plan=?",key).fetchone()
    # Query and reference count run inside one local transaction; SQL cannot change
    # a goal or write a source. Use separate per-row arithmetic for checking.
    value=c.execute("SELECT "+METRICS[p["metric"]]+" FROM rows WHERE site=?",(p["scope"],)).fetchone()[0]
    subset=c.execute("SELECT units,amount FROM rows WHERE site=?",(p["scope"],)).fetchall()
    expected=len(subset) if p["metric"]=="count" else sum(r[0 if p["metric"]=="units" else 1] for r in subset) if subset else None
    if value!=expected:raise ValueError("reference disagreement")
    receipt=hash_of([*key,value])
    if prior:
        if prior!=(value,receipt):raise ValueError("stored receipt mismatch")
        return dict(p,decision="reuse",value=value,receipt=receipt)
    c.execute("INSERT INTO reports VALUES(?,?,?,?,?,?)",(*key,value,receipt))
    return dict(p,decision="publish",value=value,receipt=receipt)

def run_day(path,day,events,crash=False,gate=None):
    c=connect(path)
    try:
        c.execute("BEGIN IMMEDIATE")
        previous=c.execute("SELECT digest,result FROM days WHERE day=?",(day,)).fetchone()
        dig=hash_of(events)
        if previous:
            if previous[0]!=dig:raise ValueError("day conflict")
            result=json.loads(previous[1])
            c.rollback()
            return result
        last=c.execute("SELECT MAX(day) FROM days").fetchone()[0] or 0
        if day!=last+1:raise ValueError("day gap")
        for e in events:ingest(c,e)
        source=c.execute("SELECT MAX(version) FROM source").fetchone()[0]
        results=[]
        current=[]
        for task,rev in c.execute("SELECT task,MAX(rev) FROM requirements GROUP BY task ORDER BY task").fetchall():
            specs=[json.loads(s[0]) for s in c.execute("SELECT spec FROM requirements WHERE task=? AND rev=? ORDER BY spec",(task,rev))]
            current.append((task,rev,specs))
        for (task,rev,specs),classification in zip(current,classify_batch(current,source,gate)):
            p=decide(c,task,rev,specs,source,classification)
            results.append(execute(c,p) if p["decision"]=="act" else p)
        c.execute("INSERT INTO days VALUES(?,?,?)",(day,dig,canon(results)))
        if crash:os._exit(77)  # after all writes, before COMMIT
        c.commit()
        return results
    finally:
        c.close()

def inspect(path):
    c=connect(path)
    try:
        return {table:c.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in ("events","requirements","source","questions","reports","days")}
    finally:c.close()

def main():
    p=argparse.ArgumentParser()
    p.add_argument("db",type=Path); p.add_argument("day",type=int);p.add_argument("events",type=Path);p.add_argument("--crash",action="store_true")
    p.add_argument("--gate",type=Path)
    a=p.parse_args()
    print(canon(run_day(a.db,a.day,json.loads(a.events.read_text()),a.crash,a.gate)))
if __name__=="__main__":main()
