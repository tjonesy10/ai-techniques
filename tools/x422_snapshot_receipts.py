"""Local execution and acceptance receipt reference; not a security sandbox."""
import hashlib
import hmac
import itertools
import json
import sqlite3
import sys
import tempfile
import time
from pathlib import Path

KEY = b"public-X422-test-key-not-production"
FIELDS = ("request", "scope", "db", "rev", "schema", "catalog", "plan", "sql_hash", "value")
def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":")).encode()

def digest(x):
    return hashlib.sha256(x).hexdigest()

def sign(x):
    return hmac.new(KEY, canonical(x), hashlib.sha256).hexdigest()

def sql(plan):
    if plan not in ("*", "a", "b"):
        raise ValueError("unsupported plan")
    return f"SELECT COUNT({plan}) FROM t"

def state(db):
    ident, rev = db.execute("SELECT ident, rev FROM meta").fetchone()
    version = db.execute("PRAGMA schema_version").fetchone()[0]
    catalog = [[row[1], row[2], row[3]] for row in db.execute("PRAGMA table_info(t)")]
    return dict(db=ident,rev=rev,schema=version,catalog=catalog)

def observe(db, request, scope, plan, intervening=lambda: None):
    db.execute("PRAGMA query_only=ON")
    db.execute("BEGIN")
    snap = state(db)
    intervening()
    statement = sql(plan)
    value = db.execute(statement).fetchone()[0]
    out = dict(snap,request=request,scope=scope,plan=plan,sql_hash=digest(statement.encode()),value=value)
    db.commit()
    return dict(out,mac=sign(out))

def accept(db, r, request, scope, plan):
    if set(r) != set(FIELDS) | {"mac"}:
        return "invalid"
    body = {k:r[k] for k in FIELDS}
    if not hmac.compare_digest(r["mac"],sign(body)):
        return "invalid"
    if (body["request"],body["scope"],body["plan"],body["sql_hash"]) != (request,scope,plan,digest(sql(plan).encode())):
        return "mismatch"
    db.execute("BEGIN IMMEDIATE")
    try:
        if any(body[k]!=v for k,v in state(db).items()):
            return "stale"
        prior = db.execute("SELECT receipt FROM accepted WHERE request=?", (request,)).fetchone()
        if prior:
            return "replay" if prior[0]==r["mac"] else "conflict"
        db.execute("INSERT INTO accepted VALUES(?,?)", (request,r["mac"]))
        db.commit()
        return "accepted"
    finally:
        if db.in_transaction:
            db.rollback()

def campaign(path):
    c,w=time.process_time(),time.perf_counter()
    results=[]
    with tempfile.TemporaryDirectory() as root:
        for i,(a,b,plan,schedule) in enumerate(itertools.product((False,True),(False,True),("*","a","b"),("none","data","ddl"))):
            p=Path(root)/f"{i}.db"
            d=sqlite3.connect(p,isolation_level=None)
            reader=sqlite3.connect(p,isolation_level=None)
            d.execute("PRAGMA journal_mode=WAL")
            d.execute("BEGIN IMMEDIATE")
            d.execute("CREATE TABLE t(a INTEGER%s,b INTEGER%s)" % (" NOT NULL" if a else "", " NOT NULL" if b else ""))
            d.execute("CREATE TABLE meta(ident TEXT,rev INTEGER)")
            d.execute("CREATE TABLE accepted(request TEXT PRIMARY KEY,receipt TEXT)")
            d.execute("INSERT INTO meta VALUES(?,1)",(f"db-{i}",))
            d.execute("INSERT INTO t VALUES(0,0)")
            d.commit()
            req,scope=f"req-{i}","synthetic-analytics"
            wrong="a" if plan=="*" else "*"
            alternate=observe(reader,req,scope,wrong)
            def writer():
                if schedule=="none": return
                d.execute("BEGIN IMMEDIATE")
                if schedule=="data":
                    d.execute("INSERT INTO t VALUES(1,1)")
                else:
                    d.execute("ALTER TABLE t ADD COLUMN extra INTEGER")
                d.execute("UPDATE meta SET rev=rev+1")
                d.commit()
            receipt=observe(reader,req,scope,plan,writer)
            alternate_status=accept(d,alternate,req,scope,plan)
            cross=accept(d,receipt,req+"-other",scope,plan)
            mutations={"value":2,"plan":wrong,"catalog":[],"rev":99,"scope":"other","request":"other","db":"other","sql_hash":"0"*64}
            mutations={k:accept(d,dict(receipt,**{k:v}),req,scope,plan) for k,v in mutations.items()}
            decision=accept(d,receipt,req,scope,plan)
            replay=accept(d,receipt,req,scope,plan)
            count=d.execute("SELECT COUNT(*) FROM accepted").fetchone()[0]
            results.append(dict(i=i,a=a,b=b,plan=plan,schedule=schedule,receipt=receipt,alternate=alternate,
                 alternate_status=alternate_status,cross=cross,mutations=mutations,decision=decision,replay=replay,
                 current=state(d),current_value=d.execute(sql(plan)).fetchone()[0],accepted_rows=count))
            reader.close();d.close()
    Path(path).write_bytes(canonical(results)+b"\n")
    print(json.dumps(dict(cases=len(results),gateway_selects=72,current_value_selects=36,intervening_commits=24,
        acceptance_commits=sum(r["accepted_rows"] for r in results),cpu_s=time.process_time()-c,wall_s=time.perf_counter()-w)))

if __name__=="__main__":
    campaign(sys.argv[1])
