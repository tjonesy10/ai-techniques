"""Atomic local two-source report over independently approved observations.

The caller is a trusted fixture controller. No live distributed authority.
"""
from contextlib import contextmanager
import json
import os

from runtime import cross_service_dependency as dep
from runtime.persistent_worker import canon, hash_of

SOURCES = ("BurntSushi/ripgrep", "astral-sh/ruff")
ROLES = ("left", "right")


@contextmanager
def transaction(path):
    with dep.transaction(path) as c:
        c.execute("""CREATE TABLE IF NOT EXISTS package_source(
            slot TEXT, rev INTEGER, body TEXT, PRIMARY KEY(slot,rev))""")
        c.execute("""CREATE TABLE IF NOT EXISTS package_comparison(
            task TEXT, rev INTEGER, body TEXT, PRIMARY KEY(task,rev))""")
        for table in ("package_source", "package_comparison"):
            for op in ("UPDATE", "DELETE"):
                c.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_{op} BEFORE {op} ON {table} "
                          "BEGIN SELECT RAISE(ABORT,'immutable comparison'); END")
        yield c


def install(path, slot, rev, manifest, identities):
    if (slot not in SOURCES or not dep.positive(rev) or not dep.digest_ok(manifest)
            or type(identities) is not list
            or any(type(p) is not list or len(p)!=3 or any(type(v) is not str for v in p)
                   or not p[0] or not p[1] for p in identities)
            or identities != sorted(identities) or len({tuple(p) for p in identities})!=len(identities)):
        raise ValueError("source shape")
    body = dict(slot=slot,rev=rev,manifest=manifest,identities=identities)
    value = hash_of(body)
    with transaction(path) as c:
        old=dep.latest(c,slot)
        if old and rev<=old[0]:
            if old==(rev,value) and c.execute("SELECT body FROM package_source WHERE slot=? AND rev=?",
                                             (slot,rev)).fetchone()==(canon(body),):
                return value
            raise ValueError("revision")
        c.execute("INSERT INTO package_source VALUES(?,?,?)",(slot,rev,canon(body)))
        c.execute("INSERT INTO dep_source VALUES(?,?,?)",(slot,rev,value))
        c.execute("INSERT OR IGNORE INTO dep_grant VALUES(?,1,1)",("source:"+slot,))
    return value


def part(task,role):
    if not dep.name_ok(task) or "|" in task or len(task)>180 or role not in ROLES:
        raise ValueError("task")
    return task+"|"+role


def compare(left,right):
    a,b={tuple(p) for p in left},{tuple(p) for p in right}
    # A shared name can have different version/source sets even if some
    # identities overlap. Name equality cannot establish identity equality.
    aa,bb={},{}
    for p in a: aa.setdefault(p[0],set()).add(p)
    for p in b: bb.setdefault(p[0],set()).add(p)
    groups = {"shared":sorted(a&b), "left_only":sorted(a-b), "right_only":sorted(b-a),
              "mismatched_names":sorted(n for n in aa.keys()&bb.keys() if aa[n]!=bb[n])}
    return {k:{"count":len(v),"digest":hash_of(v)} for k,v in groups.items()}


def candidate(c,task,rev,mode,key):
    if not dep.positive(rev) or mode not in ("snapshot","refresh"):
        return None
    evidence=[]; sets=[]; historical=[]
    for role,slot in zip(ROLES,SOURCES):
        sub=part(task,role)
        pair=dep.eligible(c,sub,key)
        if pair is None: return None
        receipt,old=pair
        if (receipt["task"]!=sub or receipt["rev"]!=rev or receipt["target"]!=task
                or receipt["mode"]!=mode or receipt["source"]!=slot):
            return None
        row=c.execute("SELECT body FROM package_source WHERE slot=? AND rev=?",
                      (slot,receipt["source_rev"])).fetchone()
        if row is None: return None
        source=json.loads(row[0])
        if (source["slot"]!=slot or source["rev"]!=receipt["source_rev"]
                or hash_of(source)!=receipt["value"]):
            return None
        evidence.append(receipt); sets.append(source["identities"]); historical.append(old)
    body=dict(task=task,rev=rev,mode=mode,operation="package-comparison/v1",
              left=evidence[0]["digest"],right=evidence[1]["digest"],
              results=compare(*sets))
    return dict(body,digest=hash_of(body)),historical


def publish(path,task,rev,mode,key,crash=None):
    with transaction(path) as c:
        pair=candidate(c,task,rev,mode,key)
        if pair is None: return None
        r,historical=pair
        prior=c.execute("SELECT body FROM package_comparison WHERE task=? AND rev=?",(task,rev)).fetchone()
        if prior:
            return ("reuse",r,historical) if prior==(canon(r),) else None
        c.execute("INSERT INTO package_comparison VALUES(?,?,?)",(task,rev,canon(r)))
        if crash=="before": os._exit(77)
    if crash=="after": os._exit(93)
    return "published",r,historical


def read(path,task,rev,mode,r,key):
    with transaction(path) as c:
        pair=candidate(c,task,rev,mode,key)
        if pair is None or canon(pair[0])!=canon(r): return None
        prior=c.execute("SELECT body FROM package_comparison WHERE task=? AND rev=?",(task,rev)).fetchone()
        return pair[1] if prior==(canon(r),) else None


def count(path,task,rev):
    with transaction(path) as c:
        return c.execute("SELECT count(*) FROM package_comparison WHERE task=? AND rev=?",(task,rev)).fetchone()[0]
