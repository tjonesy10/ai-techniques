"""Post-dispatch fixture only. Separate databases from X415; no external I/O."""
import os
import sqlite3

LOCAL = """
CREATE TABLE IF NOT EXISTS dispatch(k TEXT PRIMARY KEY, payload BLOB NOT NULL);
CREATE TABLE IF NOT EXISTS receipt(k TEXT PRIMARY KEY REFERENCES dispatch(k),
    seq INTEGER UNIQUE NOT NULL, payload BLOB NOT NULL, first_read_rev INTEGER NOT NULL);
CREATE TRIGGER IF NOT EXISTS immutable_dispatch_u BEFORE UPDATE ON dispatch BEGIN SELECT RAISE(ABORT,'dispatch immutable'); END;
CREATE TRIGGER IF NOT EXISTS immutable_dispatch_d BEFORE DELETE ON dispatch BEGIN SELECT RAISE(ABORT,'dispatch immutable'); END;
CREATE TRIGGER IF NOT EXISTS immutable_receipt_u BEFORE UPDATE ON receipt BEGIN SELECT RAISE(ABORT,'receipt immutable'); END;
CREATE TRIGGER IF NOT EXISTS immutable_receipt_d BEFORE DELETE ON receipt BEGIN SELECT RAISE(ABORT,'receipt immutable'); END;
"""
PROVIDER = """
CREATE TABLE IF NOT EXISTS grants(k TEXT PRIMARY KEY, read_ok INTEGER NOT NULL CHECK(read_ok IN(0,1)), rev INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS observed(seq INTEGER PRIMARY KEY, k TEXT NOT NULL, payload BLOB NOT NULL);
CREATE TRIGGER IF NOT EXISTS immutable_observed_u BEFORE UPDATE ON observed BEGIN SELECT RAISE(ABORT,'observed immutable'); END;
CREATE TRIGGER IF NOT EXISTS immutable_observed_d BEFORE DELETE ON observed BEGIN SELECT RAISE(ABORT,'observed immutable'); END;
"""

def connect(path, schema):
    c=sqlite3.connect(path, isolation_level=None, timeout=5)
    c.execute("PRAGMA foreign_keys=ON")
    c.execute("PRAGMA synchronous=FULL")
    if schema:
        c.executescript(schema)
    return c

def publish_receipt(local, provider, key, payload, seq, hook=None, crash=False):
    """Linearize the release decision while provider excludes grant changes.
    A later revocation cannot unsend a previously authorized result.
    This is not a guarantee about downstream network delivery time.
    """
    with connect(provider, "") as p, connect(local, "") as l:
        p.execute("BEGIN IMMEDIATE")
        grant=p.execute("SELECT read_ok,rev FROM grants WHERE k=?",(key,)).fetchone()
        if grant is None or grant[0]!=1:
            p.execute("ROLLBACK")
            return {"status":"hold_read"}
        l.execute("BEGIN IMMEDIATE")
        if hook: hook()
        mark=l.execute("SELECT payload FROM dispatch WHERE k=?",(key,)).fetchone()
        observed=p.execute("SELECT k,payload FROM observed WHERE seq=?",(seq,)).fetchone()
        if mark!=(payload,) or observed!=(key,payload):
            l.execute("ROLLBACK");p.execute("ROLLBACK")
            return {"status":"invalid_evidence"}
        prior=l.execute("SELECT seq,payload,first_read_rev FROM receipt WHERE k=?",(key,)).fetchone()
        if prior is None:
            l.execute("INSERT INTO receipt VALUES(?,?,?,?)",(key,seq,payload,grant[1]))
            first=grant[1]
        elif prior[:2]!=(seq,payload):
            l.execute("ROLLBACK");p.execute("ROLLBACK")
            return {"status":"conflict"}
        else:
            first=prior[2]
        l.execute("COMMIT")
        if crash: os._exit(94)
        result={"status":"settled","key":key,"seq":seq,"payload":payload.hex(),
                "first_read_rev":first,"release_read_rev":grant[1]}
        p.execute("COMMIT")
        return result
