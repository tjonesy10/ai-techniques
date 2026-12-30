"""Typed text observation, with exact source address and revision-bound grants.

Local benchmark boundary. The issuer is distinct from the proposer; signing a
span cannot establish that it answers a question. No actions or real credentials.
"""
import hashlib
import hmac
import json
import os

from runtime import schema_reports as base
from runtime.persistent_worker import canon, hash_of

FIELDS = {"task", "rev", "epoch", "version", "source", "address"}
MAX_SOURCE = 100_000
MAX_SPAN = 4096


def sign(contract, key):
    return hmac.new(key, b"source-text/v1\x00"+canon(contract).encode(), hashlib.sha256).hexdigest()


def setup(c):
    for table, schema in (
        ("text_sources", "version INTEGER PRIMARY KEY, body TEXT NOT NULL, digest TEXT NOT NULL"),
        ("text_contracts", "task TEXT, rev INTEGER, body TEXT, tag TEXT, PRIMARY KEY(task,rev)"),
        ("text_reports", "task TEXT, rev INTEGER, version INTEGER, body TEXT, PRIMARY KEY(task,rev,version)"),
    ):
        c.execute(f"CREATE TABLE IF NOT EXISTS {table}({schema})")
        for op in ("UPDATE", "DELETE"):
            c.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_{op.lower()}
                BEFORE {op} ON {table}
                BEGIN SELECT RAISE(ABORT,'immutable text evidence'); END""")


def install(path, version, text):
    if type(version) is not int or version < 1 or not base.string(text, MAX_SOURCE):
        raise ValueError("source")
    digest = hash_of([version, text])
    with base.transaction(path) as c:
        setup(c)
        prior = c.execute("SELECT MAX(version) FROM text_sources").fetchone()[0] or 0
        if version != prior+1:
            raise ValueError("revision")
        c.execute("INSERT INTO text_sources VALUES(?,?,?)", (version, text, digest))
    return digest


def snapshot(c):
    row = c.execute("SELECT version,body,digest FROM text_sources ORDER BY version DESC LIMIT 1").fetchone()
    if row and base.string(row[1], MAX_SOURCE) and row[2] == hash_of([row[0], row[1]]):
        return row
    return None


def candidate(contract, text):
    a = contract["address"]
    if (type(a) is not list or len(a) != 2 or any(type(i) is not int for i in a)
            or not 0 <= a[0] < a[1] <= len(text) or a[1]-a[0] > MAX_SPAN):
        raise ValueError("address")
    raw = text[a[0]:a[1]]
    r = dict(task=contract["task"], rev=contract["rev"], version=contract["version"],
             source=contract["source"], address=a, contract=hash_of(contract),
             kind="text", value=raw, raw=hash_of(raw))
    return dict(r, digest=hash_of(r))


def checked(c, b, tag, key):
    src = snapshot(c)
    if (src is None or type(b) is not dict or set(b) != FIELDS or not base.string(b["task"],128)
            or type(tag) is not str
            or any(type(b[k]) is not int or b[k]<1 for k in ("rev","epoch","version"))
            or (b["version"], b["source"]) != (src[0], src[2])):
        return None
    try:
        if not hmac.compare_digest(tag, sign(b,key)):
            return None
        if c.execute("SELECT epoch,allowed FROM grants WHERE task=?", (b["task"],)).fetchone() != (b["epoch"],1):
            return None
        return candidate(b, src[1])
    except (ValueError, TypeError, KeyError):
        return None


def authorize(path, contract, tag, key):
    with base.transaction(path) as c:
        setup(c)
        if checked(c, contract, tag, key) is None:
            return "held"
        t, v = contract["task"], contract["rev"]
        prev = c.execute("SELECT rev,body,tag FROM text_contracts WHERE task=? ORDER BY rev DESC LIMIT 1", (t,)).fetchone()
        if prev and v <= prev[0]:
            return "reuse" if prev == (v,canon(contract),tag) else "held"
        c.execute("INSERT INTO text_contracts VALUES(?,?,?,?)", (t,v,canon(contract),tag))
        return "accepted"


def current(c, task, receipt, key):
    if not base.string(task,128) or type(receipt) is not dict:
        return None
    row = c.execute("SELECT rev,body,tag FROM text_contracts WHERE task=? ORDER BY rev DESC LIMIT 1",(task,)).fetchone()
    if not row:
        return None
    try:
        b = json.loads(row[1])
        if b["task"] != task or b["rev"] != row[0]:
            return None
        expected = checked(c,b,row[2],key)
        return expected if expected is not None and canon(receipt)==canon(expected) else None
    except (ValueError, TypeError, KeyError):
        return None


def publish(path, task, receipt, key, crash=None):
    with base.transaction(path) as c:
        setup(c)
        r = current(c,task,receipt,key)
        if r is None:
            return "held"
        k = task,r["rev"],r["version"]
        row = c.execute("SELECT body FROM text_reports WHERE task=? AND rev=? AND version=?",k).fetchone()
        if row:
            return "reuse" if row == (canon(r),) else "held"
        c.execute("INSERT INTO text_reports VALUES(?,?,?,?)",(*k,canon(r)))
        if crash == "before":
            os._exit(77)
    if crash == "after":
        os._exit(93)
    return "publish"


def read(path, task, receipt, key):
    with base.transaction(path) as c:
        setup(c)
        r = current(c,task,receipt,key)
        return r is not None and c.execute(
            "SELECT body FROM text_reports WHERE task=? AND rev=? AND version=?",
            (task,r["rev"],r["version"])).fetchone() == (canon(r),)
