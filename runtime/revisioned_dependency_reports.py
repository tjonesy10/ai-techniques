"""Exact, local, revision-bound reports over a declared package graph."""
from collections import defaultdict, deque
from contextlib import contextmanager
import hashlib
import json
import os
import sqlite3


def canon(x):
    return json.dumps(x,sort_keys=True,separators=(",",":"))


def digest(x):
    return hashlib.sha256(canon(x).encode()).hexdigest()


def reachable(graph,root):
    seen=set(); stack=[root]
    while stack:
        p=stack.pop()
        if p in seen: continue
        seen.add(p)
        stack.extend(graph[p][1])
    return seen


def closure_body(graph,members):
    return (len(members),digest([[p,graph[p][0]] for p in sorted(members)]))


def bitsets(graph):
    ids=sorted(graph); pos={p:i for i,p in enumerate(ids)}
    masks=[1<<i for i in range(len(ids))]
    edges=[[pos[q] for q in graph[p][1]] for p in ids]
    while True:
        changed=False
        for i,neighbors in enumerate(edges):
            old=masks[i]
            for n in neighbors: masks[i]|=masks[n]
            changed|=old!=masks[i]
        if not changed: break
    out={}
    for i,p in enumerate(ids):
        mask=masks[i]; members=[]
        while mask:
            bit=mask & -mask
            members.append(ids[bit.bit_length()-1]);mask^=bit
        out[p]=closure_body(graph,members)
    return out


def affected(old,new):
    changed={p for p in old.keys()|new.keys() if old.get(p)!=new.get(p)}
    reverse=defaultdict(set)
    for graph in (old,new):
        for p,(_,edges) in graph.items():
            for q in edges: reverse[q].add(p)
    found=set(changed); todo=list(changed)
    while todo:
        for p in reverse[todo.pop()]:
            if p not in found:
                found.add(p);todo.append(p)
    return found & new.keys(), changed


@contextmanager
def connect(path):
    c=sqlite3.connect(path,timeout=10)
    try:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS revision(repo TEXT,rev INTEGER,manifest TEXT,graph TEXT,PRIMARY KEY(repo,rev));
        CREATE TABLE IF NOT EXISTS report(repo TEXT,rev INTEGER,root TEXT,count INTEGER,body TEXT,receipt TEXT,PRIMARY KEY(repo,rev,root));
        """)
        for t in ("revision","report"):
            for op in ("UPDATE","DELETE"):
                c.execute(f"CREATE TRIGGER IF NOT EXISTS {t}_{op} BEFORE {op} ON {t} BEGIN SELECT RAISE(ABORT,'immutable report'); END")
        c.execute("BEGIN IMMEDIATE")
        yield c
        c.commit()
    finally:
        c.close()


def head(c,repo):
    return c.execute("SELECT rev,manifest,graph FROM revision WHERE repo=? ORDER BY rev DESC LIMIT 1",(repo,)).fetchone()


def make_receipt(repo,rev,manifest,root,body):
    n,h=body
    fields=dict(repo=repo,rev=rev,manifest=manifest,root=root,count=n,body=h)
    return dict(fields,receipt=digest(fields))


def install(path,repo,rev,manifest,graph,arm,crash=None):
    assert arm in ("dfs","bitset","affected")
    raw=canon(graph)
    with connect(path) as c:
        old=head(c,repo)
        if old and rev==old[0]:
            if old[1:]!=(manifest,raw): raise ValueError("same revision different source")
            return dict(status="reuse",computed=0,reused=len(graph),changed=0,affected=0,removed=0)
        if rev!=(old[0]+1 if old else 1): raise ValueError("nonmonotone revision")
        prev=json.loads(old[2]) if old else {}
        # Same workload diagnostics for all arms. The complete controls do
        # not pay for union reverse traversal; affected count is tracked in
        # a separate auditor for them.
        changed={p for p in prev.keys()|graph.keys() if prev.get(p)!=graph.get(p)}
        if arm=="affected":
            todo,_=affected(prev,graph)
            bodies={p:(n,h) for p,n,h in c.execute("SELECT root,count,body FROM report WHERE repo=? AND rev=?",(repo,rev-1)) if p in graph and p not in todo}
            if set(bodies)!=(set(graph)-todo): raise ValueError("missing predecessor body")
            bodies.update({p:closure_body(graph,reachable(graph,p)) for p in todo})
        elif arm=="bitset":
            todo=set(graph); bodies=bitsets(graph)
        else:
            todo=set(graph);bodies={p:closure_body(graph,reachable(graph,p)) for p in graph}
        c.execute("INSERT INTO revision VALUES (?,?,?,?)",(repo,rev,manifest,raw))
        for p,body in sorted(bodies.items()):
            r=make_receipt(repo,rev,manifest,p,body)
            c.execute("INSERT INTO report VALUES (?,?,?,?,?,?)",(repo,rev,p,r["count"],r["body"],r["receipt"]))
        if crash=="before": os._exit(77)
    if crash=="after": os._exit(93)
    return dict(status="installed",computed=len(todo),reused=len(graph)-len(todo),changed=len(changed),affected=len(todo),removed=len(prev.keys()-graph.keys()))


def snapshot(path,repo):
    """Load the authoritative current read snapshot in one transaction."""
    with connect(path) as c:
        old=head(c,repo)
        if old is None: return {}
        rev,manifest,_=old
        reports={}
        for root,n,body,tag in c.execute("SELECT root,count,body,receipt FROM report WHERE repo=? AND rev=? ORDER BY root",(repo,rev)):
            r=make_receipt(repo,rev,manifest,root,(n,body))
            if r["receipt"]!=tag: raise ValueError("stored receipt mismatch")
            reports[root]=r
        return reports


def accept(snapshot,receipt):
    # Trusted transactional read snapshot, not a reusable authorization
    # object across revisions. A held receipt cannot drive an effect.
    return (type(receipt) is dict and type(receipt.get("root")) is str
            and type(receipt.get("rev")) is int and type(receipt.get("count")) is int
            and snapshot.get(receipt["root"])==receipt)


def cardinality(path,repo):
    with connect(path) as c:
        return [c.execute("SELECT COUNT(*) FROM "+t+" WHERE repo=?",(repo,)).fetchone()[0] for t in ("revision","report")]
