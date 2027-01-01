"""Synthetic durable write boundary. One shared SQLite authority domain, no external effects.

A generation reservation is durable before endpoint execution. A missing endpoint
result never authorizes another attempt. Trusted local DB is the status source;
network authentication and distributed grant propagation are outside this fixture.
"""
import os
import sqlite3
import subprocess
from contextlib import closing
from . import generation_receipt_fixture as receipts

SCHEMA = """
CREATE TABLE job(k TEXT PRIMARY KEY, payload TEXT NOT NULL, revision INTEGER NOT NULL,
 cap INTEGER NOT NULL CHECK(cap BETWEEN 1 AND 3), generation INTEGER NOT NULL DEFAULT 0,
 released INTEGER NOT NULL DEFAULT 0 CHECK(released IN(0,1)),
 requires_admission INTEGER NOT NULL DEFAULT 0 CHECK(requires_admission IN(0,1)),
 requires_auth INTEGER NOT NULL DEFAULT 0 CHECK(requires_auth IN(0,1)),
 split_release INTEGER NOT NULL DEFAULT 0 CHECK(split_release IN(0,1)));
CREATE TRIGGER immutable_split_release BEFORE UPDATE OF split_release ON job WHEN OLD.split_release!=NEW.split_release BEGIN SELECT RAISE(ABORT,'immutable release boundary'); END;
CREATE TRIGGER immutable_auth_requirement BEFORE UPDATE OF requires_auth ON job WHEN OLD.requires_auth!=NEW.requires_auth BEGIN SELECT RAISE(ABORT,'immutable auth requirement'); END;
CREATE TRIGGER immutable_admission_requirement BEFORE UPDATE OF requires_admission ON job WHEN OLD.requires_admission!=NEW.requires_admission BEGIN SELECT RAISE(ABORT,'immutable admission requirement'); END;
CREATE TABLE admissions(k TEXT PRIMARY KEY REFERENCES job,payload TEXT NOT NULL,revision INTEGER NOT NULL,cap INTEGER NOT NULL);
CREATE TRIGGER immutable_admission_update BEFORE UPDATE ON admissions BEGIN SELECT RAISE(ABORT,'immutable admission'); END;
CREATE TRIGGER immutable_admission_delete BEFORE DELETE ON admissions BEGIN SELECT RAISE(ABORT,'immutable admission'); END;
CREATE TABLE authority(k TEXT PRIMARY KEY REFERENCES job, revision INTEGER NOT NULL,
 read_ok INTEGER NOT NULL CHECK(read_ok IN(0,1)), write_ok INTEGER NOT NULL CHECK(write_ok IN(0,1)));
CREATE TABLE attempts(k TEXT REFERENCES job, generation INTEGER, revision INTEGER NOT NULL,
 payload TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN('pending','aborted','committed')),
 PRIMARY KEY(k,generation));
CREATE TABLE terminal_receipts(issuer INTEGER NOT NULL,k TEXT,generation INTEGER,revision INTEGER NOT NULL,
 payload TEXT NOT NULL,status TEXT NOT NULL CHECK(status IN('aborted','committed')),tag TEXT NOT NULL,
 PRIMARY KEY(k,generation), FOREIGN KEY(k,generation) REFERENCES attempts(k,generation));
CREATE TRIGGER immutable_terminal_update BEFORE UPDATE ON terminal_receipts BEGIN SELECT RAISE(ABORT,'immutable terminal'); END;
CREATE TRIGGER immutable_terminal_delete BEFORE DELETE ON terminal_receipts BEGIN SELECT RAISE(ABORT,'immutable terminal'); END;
CREATE TABLE effects(k TEXT, generation INTEGER, revision INTEGER, payload TEXT,
 commit_revision INTEGER, commit_write INTEGER,
 PRIMARY KEY(k,generation), FOREIGN KEY(k,generation) REFERENCES attempts(k,generation));
CREATE TABLE releases(k TEXT PRIMARY KEY REFERENCES job, generation INTEGER,
 revision INTEGER, payload TEXT, release_revision INTEGER, release_read INTEGER);
"""
def connect(path):
    db = sqlite3.connect(path, isolation_level=None, timeout=8)
    db.execute("PRAGMA foreign_keys=ON")
    db.execute("PRAGMA synchronous=FULL")
    return db

def initialize(path,k,payload,cap=2,revision=0,requires_admission=False,requires_auth=False,split_release=False):
    with closing(connect(path)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SCHEMA)
        db.execute("INSERT INTO job(k,payload,revision,cap,requires_admission,requires_auth,split_release) VALUES(?,?,?,?,?,?,?)",(k,payload,revision,cap,int(requires_admission),int(requires_auth),int(split_release)))
        db.execute("INSERT INTO authority VALUES(?,?,1,1)",(k,revision))

def observation(path,k):
    with closing(connect(path)) as db:
        row=db.execute("SELECT generation FROM job WHERE k=?",(k,)).fetchone()
        return row[0]

def reference(phase,left,rev,read,write,status,bound,auth):
    # X636 oracle, not a compiled Rust result.
    if phase=="ready" and rev and write and left: return "dispatch"
    if phase=="pending" and rev and bound and auth:
        if status=="aborted" and write and left: return "retry"
        if status=="committed" and read: return "release"
    return "hold"

def gate(binary,*fields):
    if binary=="reference":return reference(*fields)
    args=[str(int(x)) if isinstance(x,bool) else str(x) for x in fields]
    r=subprocess.run([binary,*args],capture_output=True,text=True,timeout=5,check=True)
    result=r.stdout.strip()
    if result not in ("dispatch","retry","release","hold") or r.stderr:raise ValueError("gate protocol")
    return result

def admitted(db,k):
    job=db.execute("SELECT payload,revision,cap,requires_admission FROM job WHERE k=?",(k,)).fetchone()
    if job is None:return False
    return not job[3] or db.execute("SELECT payload,revision,cap FROM admissions WHERE k=?",(k,)).fetchone()==job[:3]

def advance(path,k,expected,binary,crash=False,evidence=None):
    """Atomically compare snapshot generation, current exact status and current grant."""
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        if not admitted(db,k):return "hold_admission"
        payload,rev,cap,generation,released,requires_auth,split_release=db.execute("SELECT payload,revision,cap,generation,released,requires_auth,split_release FROM job WHERE k=?",(k,)).fetchone()
        if generation!=expected: return "stale"
        current,read,write=db.execute("SELECT revision,read_ok,write_ok FROM authority WHERE k=?",(k,)).fetchone()
        row=db.execute("SELECT revision,payload,status FROM attempts WHERE k=? AND generation=?",(k,generation)).fetchone()
        status=row[2] if row else "missing"
        binding=bool(row and row[:2]==(rev,payload))
        if status=="committed":
            effect=db.execute("SELECT revision,payload,commit_revision,commit_write FROM effects WHERE k=? AND generation=?",(k,generation)).fetchone()
            binding=bool(binding and effect==(rev,payload,rev,1))
        phase="released" if released else "pending" if generation else "ready"
        auth = binding and (not requires_auth or receipts.authenticate(db,(1,k,generation,rev,payload,status),evidence))
        decision=gate(binary,phase,cap-generation,current==rev,bool(read),bool(write),status,binding,auth)
        if decision in ("dispatch","retry"):
            cursor=db.execute("UPDATE job SET generation=generation+1 WHERE k=? AND generation=? AND released=0",(k,expected))
            if cursor.rowcount!=1:raise ValueError("reservation conflict")
            db.execute("INSERT INTO attempts VALUES(?,?,?,?,'pending')",(k,generation+1,rev,payload))
        elif decision=="release":
            if split_release:return "hold_split"
            db.execute("INSERT INTO releases VALUES(?,?,?,?,?,?)",(k,generation,rev,payload,current,read))
            db.execute("UPDATE job SET released=1 WHERE k=?",(k,))
        db.execute("COMMIT")
    if crash and decision in ("dispatch","retry"):os._exit(91)
    return decision

def endpoint(path,k,generation,abort=False,crash=False):
    """Separate process owns endpoint completion, with atomic fence and terminal status."""
    with closing(connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        if not admitted(db,k):return "hold_admission"
        row=db.execute("SELECT revision,payload,status FROM attempts WHERE k=? AND generation=?",(k,generation)).fetchone()
        if row is None:return "missing"
        rev,payload,status=row
        bound=db.execute("SELECT revision,payload FROM job WHERE k=? AND generation=?",(k,generation)).fetchone()
        if status=="pending" and bound!=(rev,payload):return "hold_admission"
        if status!="pending":return status
        current,write=db.execute("SELECT revision,write_ok FROM authority WHERE k=?",(k,)).fetchone()
        status="aborted" if abort or (current,write)!=(rev,1) else "committed"
        if status=="committed":
            db.execute("INSERT INTO effects VALUES(?,?,?,?,?,?)",(k,generation,rev,payload,current,write))
        db.execute("UPDATE attempts SET status=? WHERE k=? AND generation=?",(status,k,generation))
        if db.execute("SELECT requires_auth FROM job WHERE k=?",(k,)).fetchone()==(1,):
            fields=(1,k,generation,rev,payload,status)
            db.execute("INSERT INTO terminal_receipts VALUES(?,?,?,?,?,?,?)",(*fields,receipts.sign(fields)))
        db.execute("COMMIT")
    if crash:os._exit(92)
    return status
