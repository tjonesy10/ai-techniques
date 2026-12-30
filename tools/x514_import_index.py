"""Revision-bound static absolute import index; no execution of indexed code."""
import argparse
import ast
from collections import defaultdict, deque
import hashlib
import io
import json
from pathlib import Path
import resource
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time

REVS = (
    "00d439a94a51355233db0d2f131b2a61405fb53a",
    "34196aaede6175482cefac4e978a0d19c2cdc42f",
    "8a81a79bf8a84f4fe652552e0387fc253bdc6db1",
)
CONTRACT = f"absolute-import-v1:cpython-{sys.version_info.major}.{sys.version_info.minor}"

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"))

def digest(x):
    return hashlib.sha256(canonical(x).encode()).hexdigest()

def cpu():
    c = resource.getrusage(resource.RUSAGE_CHILDREN)
    return time.process_time() + c.ru_utime + c.ru_stime

def read_source(repo, rev):
    raw = subprocess.check_output(["git", "-C", str(repo), "archive", rev, "src", "tools", "tests"])
    data = {}
    with tarfile.open(fileobj=io.BytesIO(raw)) as tar:
        for entry in tar:
            if not entry.isfile() or not entry.name.endswith(".py"):
                continue
            path = entry.name[:-3]
            if path.endswith("/__init__"):
                path = path[:-9]
            mod = path.replace("/", ".")
            if mod in data:
                raise ValueError(f"ambiguous module {mod}")
            data[mod] = tar.extractfile(entry).read()
    return data

def declarations(raw):
    result = set()
    for n in ast.walk(ast.parse(raw)):
        if isinstance(n, ast.Import):
            result.update(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom) and not n.level and n.module:
            result.add(n.module)
            result.update(n.module+"."+a.name for a in n.names if a.name!="*")
    return sorted(result)

class ReferenceVisitor(ast.NodeVisitor):
    def __init__(self):
        self.names = set()
    def visit_Import(self, node):
        for alias in node.names:
            self.names.add(alias.name)
    def visit_ImportFrom(self, node):
        if node.level == 0 and node.module:
            self.names.add(node.module)
            for alias in node.names:
                if alias.name != "*":
                    self.names.add(".".join((node.module, alias.name)))

def graph_of(raw, current):
    return {m: sorted(set(names).intersection(current)) for m,names in raw.items()}

def reverse_closures(graph):
    rev = defaultdict(set)
    for src, targets in graph.items():
        for target in targets:
            rev[target].add(src)
    out = {}
    for target in sorted(graph):
        seen, q = {target}, deque([target])
        while q:
            for m in rev[q.popleft()]:
                if m not in seen:
                    seen.add(m)
                    q.append(m)
        out[target] = sorted(seen - {target})
    return out

def forward_reference(graph):
    out = {m: [] for m in graph}
    for src in sorted(graph):
        seen, todo = set(), [src]
        while todo:
            m = todo.pop()
            if m in seen:
                continue
            seen.add(m)
            todo.extend(graph[m])
        for m in seen - {src}:
            out[m].append(src)
    return out

def receipts(rev, manifest, graph, closures):
    return {m: {"revision":rev, "manifest":manifest, "graph":graph,
                "target":m, "closure":closure} for m,closure in closures.items()}

def certify(actual, expected):
    return actual == expected

def initialize(db):
    db.executescript("""
    CREATE TABLE current(singleton INTEGER PRIMARY KEY CHECK(singleton=1), rev TEXT);
    INSERT INTO current VALUES(1,NULL);
    CREATE TABLE cache(contract TEXT,key TEXT,decl TEXT,PRIMARY KEY(contract,key));
    CREATE TABLE evidence(rev TEXT PRIMARY KEY, manifest TEXT, graph TEXT, declarations TEXT);
    CREATE TABLE receipts(rev TEXT,target TEXT,body TEXT,PRIMARY KEY(rev,target));
    """)

def read_receipts(db,rev):
    return {m:json.loads(b) for m,b in db.execute("SELECT target,body FROM receipts WHERE rev=?",(rev,))}

def pointer(db):
    return db.execute("SELECT rev FROM current WHERE singleton=1").fetchone()[0]

def run_arm(repo, path, arm, refs):
    t0,c0=time.perf_counter(),cpu()
    db=sqlite3.connect(path)
    initialize(db)
    memo={}
    stages=[]
    audit=0.0
    cnt=defaultdict(int)
    stream=[]
    for i,rev in enumerate(REVS):
        st, sc=time.perf_counter(),cpu()
        if i:
            with db:
                db.execute("UPDATE current SET rev=NULL")
            if arm=="durable":
                db.close()
                db=sqlite3.connect(path)
            a0=cpu()
            assert pointer(db) is None
            for prior in REVS[:i]:
                actual=read_receipts(db,prior)
                assert actual==refs[prior]["receipts"]
                cnt["gap_historical"]+=len(actual)
            cnt["gap_holds"]+=1
            gap_audit=cpu()-a0
            audit+=gap_audit
        else:
            gap_audit=0
        if arm=="direct":
            memo.clear()
        data=read_source(repo,rev)
        hashes={m:hashlib.sha256(b).hexdigest() for m,b in data.items()}
        decl={}
        hits=misses=0
        with db:
            db.execute("BEGIN IMMEDIATE")
            for m in sorted(data):
                key=hashes[m]
                if arm=="durable":
                    found=db.execute("SELECT decl FROM cache WHERE contract=? AND key=?",(CONTRACT,key)).fetchone()
                    names=json.loads(found[0]) if found else None
                else:
                    names=memo.get(key)
                if names is None:
                    names=declarations(data[m])
                    misses+=1
                    if arm=="durable":
                        db.execute("INSERT INTO cache VALUES(?,?,?)",(CONTRACT,key,canonical(names)))
                    else:
                        memo[key]=names
                else:
                    hits+=1
                decl[m]=names
            g=graph_of(decl,data)
            manifest=digest(hashes)
            gd=digest(g)
            actual=receipts(rev,manifest,gd,reverse_closures(g))
            db.execute("INSERT INTO evidence VALUES(?,?,?,?)",(rev,manifest,gd,digest(decl)))
            db.executemany("INSERT INTO receipts VALUES(?,?,?)",((rev,m,canonical(r)) for m,r in actual.items()))
            db.execute("UPDATE current SET rev=?",(rev,))
        stages.append({"revision":rev,"files":len(data),"bytes":sum(map(len,data.values())),
                       "edges":sum(map(len,g.values())),"parse_calls":misses,"hits":hits,
                       "cpu":cpu()-sc-gap_audit,"wall":time.perf_counter()-st})
        a0=cpu()
        ref=refs[rev]
        assert pointer(db)==rev
        assert (manifest,gd,digest(decl))==ref["digests"]
        actual=read_receipts(db,rev)
        assert actual==ref["receipts"]
        for m,r in actual.items():
            assert certify(r,ref["receipts"][m])
            cnt["exact"]+=1
            for field, bad in (("revision","wrong"),("manifest","0"*64),("graph","0"*64),
                               ("target","nonexistent"),("closure",r["closure"]+["nonexistent"])):
                assert not certify(dict(r,**{field:bad}),ref["receipts"][m])
                cnt["mutants"]+=1
        for prior in REVS[:i]:
            old=read_receipts(db,prior)
            for m,r in old.items():
                assert certify(r,refs[prior]["receipts"][m])
                assert not certify(r,ref["receipts"].get(m))
                cnt["historical"]+=1
                cnt["stale"]+=1
        stream.append(digest(actual))
        audit+=cpu()-a0
    count=db.execute("SELECT count(*) FROM cache").fetchone()[0] if arm=="durable" else len(memo)
    db.close()
    return dict(arm=arm,stages=stages,counts=dict(cnt),cache_entries=count,db_bytes=path.stat().st_size,
                cpu=cpu()-c0-audit,wall_including_audit=time.perf_counter()-t0,audit_cpu=audit,digest=digest(stream))

def reference(repo):
    refs={}
    for rev in REVS:
        data=read_source(repo,rev)
        decl={}
        for m,b in data.items():
            v=ReferenceVisitor()
            v.visit(ast.parse(b))
            decl[m]=sorted(v.names)
        graph={m:sorted(n for n in names if n in data) for m,names in decl.items()}
        manifest=digest({m:hashlib.sha256(b).hexdigest() for m,b in data.items()})
        gd=digest(graph)
        refs[rev]={"digests":(manifest,gd,digest(decl)),"receipts":receipts(rev,manifest,gd,forward_reference(graph))}
    return refs

def main():
    p=argparse.ArgumentParser()
    p.add_argument("repo",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    c0=cpu()
    refs=reference(args.repo)
    refcpu=cpu()-c0
    changes=[]
    for a,b in zip(REVS,REVS[1:]):
        old,new=refs[a]["receipts"],refs[b]["receipts"]
        shared=old.keys() & new.keys()
        changed=sum(old[m]["closure"]!=new[m]["closure"] for m in shared)
        changes.append(dict(shared=len(shared),changed=changed,unchanged=len(shared)-changed,added=len(new.keys()-old.keys()),removed=len(old.keys()-new.keys())))
    passes=[]
    with tempfile.TemporaryDirectory() as tmp:
        for i,order in enumerate((("direct","volatile","durable"),("durable","volatile","direct"))):
            passes.append({arm:run_arm(args.repo,Path(tmp)/f"{i}-{arm}.db",arm,refs) for arm in order})
    n=sum(len(r["receipts"]) for r in refs.values())
    stale=sum(len(refs[rev]["receipts"])*(len(REVS)-i-1) for i,rev in enumerate(REVS))
    allruns=[r for ps in passes for r in ps.values()]
    gates=[True,all(r["counts"]["exact"]==n for r in allruns),
           all(r["counts"]["historical"]==r["counts"]["stale"]==r["counts"]["gap_historical"]==stale and r["counts"]["gap_holds"]==2 for r in allruns),
           all(r["counts"]["mutants"]==5*n for r in allruns) and len({r["digest"] for r in allruns})==1,
           all(sum(s["parse_calls"] for s in ps["durable"]["stages"][1:])<=0.2*sum(s["parse_calls"] for s in ps["direct"]["stages"][1:]) and sum(s["parse_calls"] for s in ps["durable"]["stages"])<=0.4*sum(s["parse_calls"] for s in ps["direct"]["stages"]) for ps in passes),
           all(ps["durable"]["cpu"]<=0.8*ps["direct"]["cpu"] and ps["durable"]["cpu"]<=1.2*ps["volatile"]["cpu"] for ps in passes)]
    obj=dict(revisions=REVS,contract=CONTRACT,passes=passes,changes=changes,reference_cpu=refcpu,gates=gates,rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
    args.output.write_text(json.dumps(obj,indent=2)+"\n")
    print(json.dumps(obj,indent=2))

if __name__=="__main__":
    main()
