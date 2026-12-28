"""Local mock effect gateway after Rust prefix evaluation; no external tool access."""
import json
import os
import pathlib
import sqlite3
import sys
from sqlite_fixture import execute

LOCAL="""
CREATE TABLE IF NOT EXISTS effect_pool(id INTEGER PRIMARY KEY CHECK(id=1), cap INTEGER NOT NULL CHECK(cap BETWEEN 0 AND 2));
CREATE TRIGGER IF NOT EXISTS effect_pool_immutable_update BEFORE UPDATE ON effect_pool BEGIN SELECT RAISE(ABORT,'immutable cap'); END;
CREATE TRIGGER IF NOT EXISTS effect_pool_immutable_delete BEFORE DELETE ON effect_pool BEGIN SELECT RAISE(ABORT,'immutable cap'); END;
CREATE TABLE IF NOT EXISTS intents(k TEXT PRIMARY KEY, payload BLOB NOT NULL, units INTEGER NOT NULL CHECK(units=1));
CREATE TABLE IF NOT EXISTS settlements(k TEXT PRIMARY KEY REFERENCES intents(k), payload BLOB NOT NULL);
"""
PROVIDER="""
CREATE TABLE IF NOT EXISTS authority(k TEXT PRIMARY KEY, read_ok INTEGER, write_ok INTEGER, revision TEXT);
CREATE TABLE IF NOT EXISTS effects(k TEXT PRIMARY KEY, payload BLOB NOT NULL);
"""
def connect(path,schema):
    c=sqlite3.connect(path,isolation_level=None,timeout=5)
    c.execute("PRAGMA synchronous=FULL")
    c.execute("PRAGMA foreign_keys=ON")
    c.executescript(schema)
    return c
def crash(at,mode):
    if mode==at:os._exit({"intent":81,"provider":82,"settlement":83}[at])

def advance(local, provider, binary, graph, request, cap, mode, lock_hook=None):
    if type(cap) is not int or not 0<=cap<=2:raise ValueError("fixture cap")
    # Only an Approved act prefix is admissible; never use the simulated
    # Completed phase or fake receipt as authority.
    result=execute(local,binary,graph,request,"normal")
    if result["status"]=="conflict":return "conflict"
    fields=result["trace"].rstrip("\n").split("\t")
    if len(fields)!=8 or fields[1:7]!=["budget","Approved","6","4","6","Some(Act)"]:
        return "not_eligible"
    q=request.decode("ascii").split()
    key=json.dumps([*q[1:5],q[0]],separators=(",",":"))
    # Length-prefix exact graph/request binding. Trusted fixture files only.
    payload=len(graph).to_bytes(8,"big")+graph+request
    revision=q[4]
    with connect(local,LOCAL) as l, connect(provider,PROVIDER) as p:
        if lock_hook is None:
            l.execute("BEGIN IMMEDIATE")
        else:
            # Test harness forces overlapping live transactions, not just two jobs.
            lock_hook("ready")
            l.execute("PRAGMA busy_timeout=0")
            try:
                l.execute("BEGIN IMMEDIATE")
            except sqlite3.OperationalError as e:
                if e.sqlite_errorcode!=sqlite3.SQLITE_BUSY:raise
                lock_hook("busy")
                l.execute("PRAGMA busy_timeout=5000")
                l.execute("BEGIN IMMEDIATE")
            lock_hook("acquired")
            l.execute("PRAGMA busy_timeout=5000")
        pool=l.execute("SELECT cap FROM effect_pool WHERE id=1").fetchone()
        if pool is None:
            # Existing legacy reservations may not silently acquire a new cap.
            if l.execute("SELECT 1 FROM intents LIMIT 1").fetchone():
                l.execute("ROLLBACK");return "cap_conflict"
            l.execute("INSERT INTO effect_pool VALUES(1,?)",(cap,))
        elif pool[0]!=cap:
            l.execute("ROLLBACK");return "cap_conflict"
        prior=l.execute("SELECT payload FROM intents WHERE k=?",(key,)).fetchone()
        if prior is not None and prior[0]!=payload:
            l.execute("ROLLBACK");return "conflict"
        if prior is None:
            reserved=l.execute("SELECT coalesce(sum(units),0) FROM intents").fetchone()[0]
            if reserved+1>cap:
                l.execute("COMMIT");return "budget"
            l.execute("INSERT INTO intents VALUES(?,?,1)",(key,payload))
        l.execute("COMMIT")
        if prior is None:crash("intent",mode)
        # Provider transaction is the linearization point, separate DB.
        # Authority comes from the test service ledger, not model/request bits.
        p.execute("BEGIN IMMEDIATE")
        grant=p.execute("SELECT read_ok,write_ok,revision FROM authority WHERE k=?",(key,)).fetchone()
        if grant is None or grant[0]!=1:
            p.execute("ROLLBACK");return "hold_read"
        row=p.execute("SELECT payload FROM effects WHERE k=?",(key,)).fetchone()
        if row is not None:
            if row[0]!=payload:
                p.execute("ROLLBACK");return "conflict"
        else:
            if grant[1]!=1 or grant[2]!=revision:
                p.execute("ROLLBACK");return "hold_write"
            p.execute("INSERT INTO effects VALUES(?,?)",(key,payload))
        p.execute("COMMIT")
        if row is None:crash("provider",mode)
        # Mock receipt is the exact committed provider row. Its read is
        # authorized at provider transaction time, not a fresh write grant.
        l.execute("BEGIN IMMEDIATE")
        previous=l.execute("SELECT payload FROM settlements WHERE k=?",(key,)).fetchone()
        if previous is not None and previous[0]!=payload:
            l.execute("ROLLBACK");return "conflict"
        if previous is None:l.execute("INSERT INTO settlements VALUES(?,?)",(key,payload))
        l.execute("COMMIT")
        if previous is None:crash("settlement",mode)
        return "settled"

if __name__=="__main__":
    local,provider,binary,path,cap,mode=sys.argv[1:]
    if mode not in ("normal","intent","provider","settlement") or cap not in ("0","1","2"):raise ValueError("fixture")
    print(json.dumps(advance(local,provider,binary,pathlib.Path(path).read_bytes(),sys.stdin.buffer.read(4097),int(cap),mode)))
