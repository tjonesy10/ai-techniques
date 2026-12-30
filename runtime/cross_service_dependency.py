"""Local confirmed dependency adapter. Fixture key is not production authority."""
from contextlib import contextmanager
import hashlib
import hmac
import json
import os
import sqlite3

from runtime.persistent_worker import canon, hash_of

FIELDS = {"task", "rev", "mode", "source", "source_rev", "value",
          "source_epoch", "target_epoch", "offer", "target"}


@contextmanager
def transaction(path):
    c = sqlite3.connect(path, timeout=10)
    try:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS dep_source(slot TEXT, rev INTEGER, value TEXT,
            PRIMARY KEY(slot,rev));
        CREATE TABLE IF NOT EXISTS dep_grant(scope TEXT PRIMARY KEY, epoch INTEGER, allowed INTEGER);
        CREATE TABLE IF NOT EXISTS dep_offer(task TEXT, rev INTEGER, body TEXT,
            PRIMARY KEY(task,rev));
        CREATE TABLE IF NOT EXISTS dep_approval(task TEXT, rev INTEGER, body TEXT, tag TEXT,
            PRIMARY KEY(task,rev));
        CREATE TABLE IF NOT EXISTS dep_report(task TEXT, rev INTEGER, body TEXT,
            PRIMARY KEY(task,rev));
        """)
        for table in ("dep_source", "dep_offer", "dep_approval", "dep_report"):
            for op in ("UPDATE", "DELETE"):
                c.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_{op} BEFORE {op} ON {table} "
                          "BEGIN SELECT RAISE(ABORT,'immutable dependency'); END")
        c.execute("BEGIN IMMEDIATE")
        yield c
        c.commit()
    finally:
        c.close()


def digest_ok(v):
    return type(v) is str and len(v) == 64 and all(ch in "0123456789abcdef" for ch in v)


def name_ok(v):
    return type(v) is str and 0 < len(v) <= 256


def positive(v):
    return type(v) is int and v > 0


def latest(c, slot):
    return c.execute("SELECT rev,value FROM dep_source WHERE slot=? ORDER BY rev DESC LIMIT 1", (slot,)).fetchone()


def install(path, slot, rev, value):
    if not name_ok(slot) or not positive(rev) or not digest_ok(value):
        raise ValueError("source")
    with transaction(path) as c:
        old = latest(c, slot)
        if old and rev <= old[0]:
            if old == (rev, value):
                return "reuse"
            raise ValueError("nonmonotone source")
        c.execute("INSERT INTO dep_source VALUES(?,?,?)", (slot, rev, value))
        c.execute("INSERT OR IGNORE INTO dep_grant VALUES(?,1,1)", ("source:"+slot,))
        return "installed"


def grant(path, scope, allowed):
    if not name_ok(scope) or type(allowed) is not bool:
        raise ValueError("grant")
    with transaction(path) as c:
        if c.execute("UPDATE dep_grant SET epoch=epoch+1,allowed=? WHERE scope=?",
                     (int(allowed),scope)).rowcount != 1:
            raise ValueError("scope")
        return c.execute("SELECT epoch FROM dep_grant WHERE scope=?", (scope,)).fetchone()[0]


def sign(body, key):
    return hmac.new(key, b"dependency/v1\0"+canon(body).encode(), hashlib.sha256).hexdigest()


def offer(path, task, rev, target, mode, options):
    # Options are explicitly displayed identities and revisions, not an inference.
    if (not name_ok(task) or not name_ok(target) or not positive(rev)
            or mode not in ("snapshot", "refresh")
            or type(options) is not list or not options
            or any(type(o) is not list or len(o)!=3 or not name_ok(o[0])
                   or not positive(o[1]) or not digest_ok(o[2]) for o in options)
            or len({tuple(o) for o in options})!=len(options)):
        raise ValueError("offer")
    b = dict(task=task,rev=rev,target=target,mode=mode,options=options)
    with transaction(path) as c:
        old = c.execute("SELECT rev,body FROM dep_offer WHERE task=? ORDER BY rev DESC LIMIT 1",(task,)).fetchone()
        if old and rev <= old[0]:
            if old == (rev,canon(b)):
                return hash_of(b)
            raise ValueError("offer revision")
        c.execute("INSERT INTO dep_offer VALUES(?,?,?)",(task,rev,canon(b)))
        c.execute("INSERT OR IGNORE INTO dep_grant VALUES(?,1,1)",("target:"+task,))
    return hash_of(b)


def active_offer(c, task):
    row = c.execute("SELECT rev,body FROM dep_offer WHERE task=? ORDER BY rev DESC LIMIT 1",(task,)).fetchone()
    return (row[0],json.loads(row[1])) if row else None


def check(c, b, tag, key, accepting=False):
    if (type(b) is not dict or set(b)!=FIELDS or type(tag) is not str
            or any(not name_ok(b[k]) for k in ("task","target","source"))
            or any(not positive(b[k]) for k in ("rev","source_rev","source_epoch","target_epoch"))
            or not digest_ok(b["value"]) or not digest_ok(b["offer"])):
        return None
    if not hmac.compare_digest(sign(b,key),tag):
        return None
    active = active_offer(c,b["task"])
    if not active or active[0]!=b["rev"]:
        return None
    o = active[1]
    if (b["offer"]!=hash_of(o) or b["target"]!=o["target"] or b["mode"]!=o["mode"]
            or [b["source"],b["source_rev"],b["value"]] not in o["options"]):
        return None
    for scope, epoch in (("source:"+b["source"],b["source_epoch"]),("target:"+b["task"],b["target_epoch"])):
        if c.execute("SELECT epoch,allowed FROM dep_grant WHERE scope=?",(scope,)).fetchone()!=(epoch,1):
            return None
    old = c.execute("SELECT value FROM dep_source WHERE slot=? AND rev=?",(b["source"],b["source_rev"])).fetchone()
    current = latest(c,b["source"])
    if old!=(b["value"],) or current is None:
        return None
    historical = current!=(b["source_rev"],b["value"])
    if historical and (accepting or b["mode"]=="refresh"):
        return None
    r = dict(task=b["task"],rev=b["rev"],target=b["target"],mode=b["mode"],
             source=b["source"],source_rev=b["source_rev"],value=b["value"],
             approval=hash_of(b))
    return dict(r,digest=hash_of(r)),historical


def approve(path,b,tag,key):
    with transaction(path) as c:
        if check(c,b,tag,key,accepting=True) is None:
            return "held"
        k=(b["task"],b["rev"])
        prior=c.execute("SELECT body,tag FROM dep_approval WHERE task=? AND rev=?",k).fetchone()
        if prior:
            return "reuse" if prior==(canon(b),tag) else "held"
        c.execute("INSERT INTO dep_approval VALUES(?,?,?,?)",(*k,canon(b),tag))
        return "accepted"


def eligible(c,task,key):
    active=active_offer(c,task)
    if not active:
        return None
    row=c.execute("SELECT body,tag FROM dep_approval WHERE task=? AND rev=?",(task,active[0])).fetchone()
    if not row:
        return None
    b=json.loads(row[0])
    if b.get("task")!=task or b.get("rev")!=active[0]:
        return None
    return check(c,b,row[1],key)


def publish(path,task,key,crash=None):
    with transaction(path) as c:
        pair=eligible(c,task,key)
        if pair is None:
            return "held",None,None
        r,historical=pair
        k=(task,r["rev"])
        old=c.execute("SELECT body FROM dep_report WHERE task=? AND rev=?",k).fetchone()
        if old:
            return ("reuse",r,historical) if old==(canon(r),) else ("held",None,None)
        c.execute("INSERT INTO dep_report VALUES(?,?,?)",(*k,canon(r)))
        if crash=="before":
            os._exit(77)
    if crash=="after":
        os._exit(93)
    return "publish",r,historical


def read(path,task,r,key):
    with transaction(path) as c:
        pair=eligible(c,task,key)
        if pair is None or canon(r)!=canon(pair[0]):
            return None
        row=c.execute("SELECT body FROM dep_report WHERE task=? AND rev=?",(task,r["rev"])).fetchone()
        return {"historical":pair[1],"receipt":pair[0]} if row==(canon(r),) else None
