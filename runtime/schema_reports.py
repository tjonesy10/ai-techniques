"""Local typed read-only report boundary, with explicit fixture authorization."""
import hashlib
import hmac
import json
import sqlite3
from contextlib import contextmanager
from runtime.persistent_worker import canon, hash_of

KEY=b"X452-public-fixture-key"
MAX_ROWS=10000
MAX_INT=10**9

@contextmanager
def transaction(path):
    c=sqlite3.connect(path,isolation_level=None)
    try:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript("""
        CREATE TABLE IF NOT EXISTS snapshots(version INTEGER PRIMARY KEY, schema TEXT NOT NULL, digest TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS source_rows(pos INTEGER PRIMARY KEY,payload TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS grants(task TEXT PRIMARY KEY,epoch INTEGER,allowed INTEGER);
        CREATE TABLE IF NOT EXISTS offers(task TEXT,rev INTEGER,digest TEXT,body TEXT,PRIMARY KEY(task,rev,digest));
        CREATE TABLE IF NOT EXISTS approvals(task TEXT,rev INTEGER,body TEXT,tag TEXT,PRIMARY KEY(task,rev));
        CREATE TABLE IF NOT EXISTS reports(task TEXT,rev INTEGER,version INTEGER,body TEXT,PRIMARY KEY(task,rev,version));
        CREATE TRIGGER IF NOT EXISTS no_offer_update BEFORE UPDATE ON offers BEGIN SELECT RAISE(ABORT,'immutable offer'); END;
        CREATE TRIGGER IF NOT EXISTS no_offer_delete BEFORE DELETE ON offers BEGIN SELECT RAISE(ABORT,'immutable offer'); END;
        CREATE TRIGGER IF NOT EXISTS no_approval_update BEFORE UPDATE ON approvals BEGIN SELECT RAISE(ABORT,'immutable approval'); END;
        CREATE TRIGGER IF NOT EXISTS no_approval_delete BEFORE DELETE ON approvals BEGIN SELECT RAISE(ABORT,'immutable approval'); END;
        CREATE TRIGGER IF NOT EXISTS no_report_update BEFORE UPDATE ON reports BEGIN SELECT RAISE(ABORT,'immutable report'); END;
        CREATE TRIGGER IF NOT EXISTS no_report_delete BEFORE DELETE ON reports BEGIN SELECT RAISE(ABORT,'immutable report'); END;
        """)
        c.execute("BEGIN IMMEDIATE")
        yield c
        c.commit()
    finally:c.close()

def string(v,n=1000):
    return type(v) is str and 0<len(v)<=n
def integer(v):
    return type(v) is int and abs(v)<=MAX_INT
def schema_ok(s):
    return (type(s) is dict and set(s)=={"table","columns"} and string(s["table"],128)
            and type(s["columns"]) is list and 1<=len(s["columns"])<=64
            and all(type(x) is list and len(x)==2 and string(x[0],128) and x[1] in ("text","int")
                    for x in s["columns"]) and len({x[0] for x in s["columns"]})==len(s["columns"]))
def value_ok(v,t):
    return (type(v) is str and len(v)<=1000) if t=="text" else integer(v)
def rows_ok(s,rows):
    return (type(rows) is list and len(rows)<=MAX_ROWS and all(type(r) is list and len(r)==len(s["columns"])
            and all(v is None or value_ok(v,t) for v,(_,t) in zip(r,s["columns"])) for r in rows))
def plan_ok(s,p):
    if type(p) is not dict or set(p)!={"filter","value","agg","measure"}:return False
    if type(p["agg"]) is not str:return False
    types=dict(s["columns"])
    # Explicit whole-table scope uses a distinct, signed null/null pair.
    # Missing, misspelled or null-valued equality predicates do not widen scope.
    if p["filter"] is None:
        if p["value"] is not None:return False
    elif type(p["filter"]) is not str or p["filter"] not in types or not value_ok(p["value"],types[p["filter"]]):return False
    return ((p["agg"]=="count" and p["measure"] is None) or
            (p["agg"]=="sum" and type(p["measure"]) is str and types.get(p["measure"])=="int"))
def catalog(s,rows):
    """All observed equality predicates, count and each integer sum. Proposal only."""
    if not schema_ok(s) or not rows_ok(s,rows):raise ValueError("invalid source")
    for i,(col,t) in enumerate(s["columns"]):
        for v in sorted({r[i] for r in rows if r[i] is not None}):
            yield dict(filter=col,value=v,agg="count",measure=None)
            for m,mt in s["columns"]:
                if mt=="int":yield dict(filter=col,value=v,agg="sum",measure=m)

def install(path,version,schema,rows):
    """Trusted source writer; immutable revision identities."""
    if type(version) is not int or version<1 or not schema_ok(schema) or not rows_ok(schema,rows):
        raise ValueError("bad source")
    sd=canon(schema);dig=hash_of([schema,rows])
    with transaction(path) as c:
        prior=c.execute("SELECT MAX(version) FROM snapshots").fetchone()[0] or 0
        if version!=prior+1:raise ValueError("source revision")
        c.execute("INSERT INTO snapshots VALUES(?,?,?)",(version,sd,dig))
        c.execute("DELETE FROM source_rows")
        c.executemany("INSERT INTO source_rows VALUES(?,?)",((i,canon(r)) for i,r in enumerate(rows)))
    return dig
def snapshot(c):
    head=c.execute("SELECT version,schema,digest FROM snapshots ORDER BY version DESC LIMIT 1").fetchone()
    if not head:return None
    try:
        v,raw,dig=head;s=json.loads(raw)
        rs=c.execute("SELECT pos,payload FROM source_rows ORDER BY pos").fetchall()
        rows=[json.loads(r[1]) for r in rs]
        if ([r[0] for r in rs]!=list(range(len(rows))) or not schema_ok(s) or not rows_ok(s,rows)
            or hash_of([s,rows])!=dig):return None
        return v,s,dig,rows
    except (TypeError,ValueError):return None
def set_grant(path,task,allow):
    if not string(task,128) or type(allow) is not bool:raise ValueError("grant")
    with transaction(path) as c:
        c.execute("INSERT INTO grants VALUES(?,1,?) ON CONFLICT(task) DO UPDATE SET epoch=epoch+1,allowed=excluded.allowed",(task,int(allow)))
        return c.execute("SELECT epoch FROM grants WHERE task=?",(task,)).fetchone()[0]

def current_offer(c,task):
    rows=c.execute("SELECT digest,body FROM offers WHERE task=? AND rev=(SELECT MAX(rev) FROM offers WHERE task=?)",(task,task)).fetchall()
    if len(rows)!=1:return None
    dig,raw=rows[0]
    try:
        b=json.loads(raw)
        if b["task"]!=task or hash_of(b)!=dig:return None
        return dig,b
    except (ValueError,KeyError,TypeError):return None

def open_offer(path,task,rev,prompt,options):
    """Untrusted proposal ingress. Does not create any authorization."""
    if not string(task,128) or type(rev) is not int or rev<1 or not string(prompt,5000) or type(options) is not list or not 1<=len(options)<=8:
        return {"status":"held"}
    with transaction(path) as c:
        src=snapshot(c)
        if src is None or not all(plan_ok(src[1],p) for p in options) or len({canon(p) for p in options})!=len(options):
            return {"status":"held"}
        b=dict(task=task,rev=rev,prompt=prompt,schema=hash_of(src[1]),options=options)
        dig=hash_of(b);prev=c.execute("SELECT MAX(rev) FROM offers WHERE task=?",(task,)).fetchone()[0]
        if prev is not None and rev<prev:return {"status":"held"}
        n=c.execute("INSERT OR IGNORE INTO offers VALUES(?,?,?,?)",(task,rev,dig,canon(b))).rowcount
        return dict(status="conflict" if current_offer(c,task) is None else "opened" if n else "replay",digest=dig)
def sign(body):
    return hmac.new(KEY,b"X452/intent/v1\0"+canon(body).encode(),hashlib.sha256).hexdigest()
def check(c,b,tag,src):
    if type(b) is not dict or set(b)!={"task","rev","offer","epoch","mode","plan"} or type(tag) is not str or src is None:
        return None
    if not string(b["task"],128) or type(b["rev"]) is not int or type(b["epoch"]) is not int or not hmac.compare_digest(sign(b),tag):return None
    active=current_offer(c,b["task"])
    if active is None:return None
    dig,o=active
    if b["rev"]!=o["rev"] or b["offer"]!=dig or o["schema"]!=hash_of(src[1]) or c.execute("SELECT epoch,allowed FROM grants WHERE task=?",(b["task"],)).fetchone()!=(b["epoch"],1):return None
    if b["mode"]=="none" and b["plan"] is None:return "none"
    if not plan_ok(src[1],b["plan"]):return None
    present=any(canon(p)==canon(b["plan"]) for p in o["options"])
    return "approved" if (b["mode"]=="select" and present) or (b["mode"]=="correct" and not present) else None
def approve(path,b,tag):
    with transaction(path) as c:
        v=check(c,b,tag,snapshot(c))
        if v!="approved":return {"status":v or "held"}
        prev=c.execute("SELECT body,tag FROM approvals WHERE task=? AND rev=?",(b["task"],b["rev"])).fetchone()
        if prev:return {"status":"replay" if prev==(canon(b),tag) else "held"}
        c.execute("INSERT INTO approvals VALUES(?,?,?,?)",(b["task"],b["rev"],canon(b),tag));return {"status":"accepted"}
def eligible(c,task):
    src=snapshot(c);o=current_offer(c,task)
    if not src or not o:return None
    raw=c.execute("SELECT body,tag FROM approvals WHERE task=? AND rev=?",(task,o[1]["rev"])).fetchone()
    if not raw:return None
    try:b=json.loads(raw[0])
    except ValueError:return None
    if b.get("task")!=task or b.get("rev")!=o[1]["rev"] or check(c,b,raw[1],src)!="approved":return None
    return src,b

def compute(c,src,b,task):
    v,s,dig,rows=src;p=b["plan"];cols=[x[0] for x in s["columns"]]
    if p["filter"] is None:
        where="";params=();selected=rows
    else:
        i=cols.index(p["filter"])
        where=f" WHERE json_extract(payload,'$[{i}]') = ?";params=(p["value"],)
        selected=[r for r in rows if r[i]==p["value"]]
    if p["agg"]=="count":expr="COUNT(*)";expected=len(selected)
    else:
        j=cols.index(p["measure"]);expr=f"SUM(json_extract(payload,'$[{j}]'))"
        vals=[r[j] for r in selected if r[j] is not None];expected=sum(vals) if vals else None
    value=c.execute("SELECT "+expr+" FROM source_rows"+where,params).fetchone()[0]
    if type(value) is not type(expected) or value!=expected:raise ValueError("reference disagreement")
    report=dict(task=task,rev=b["rev"],version=v,schema=hash_of(s),source=dig,plan=p,value=value,approval=hash_of(b))
    return dict(report,receipt=hash_of(report))
def generate(path,task):
    with transaction(path) as c:
        e=eligible(c,task)
        if not e:return {"status":"held"}
        r=compute(c,*e,task);key=(task,r["rev"],r["version"])
        prior=c.execute("SELECT body FROM reports WHERE task=? AND rev=? AND version=?",key).fetchone()
        if prior:return dict(status="reuse",report=r) if prior==(canon(r),) else {"status":"held"}
        c.execute("INSERT INTO reports VALUES(?,?,?,?)",(*key,canon(r)))
        return dict(status="publish",report=r)
def read(path,task,r):
    with transaction(path) as c:
        e=eligible(c,task)
        if not e or type(r) is not dict:return False
        actual=compute(c,*e,task)
        return canon(actual)==canon(r) and c.execute("SELECT body FROM reports WHERE task=? AND rev=? AND version=?",(task,actual["rev"],actual["version"])).fetchone()==(canon(actual),)
