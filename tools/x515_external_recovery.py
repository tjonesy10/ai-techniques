"""Static dependency index transfer and process-exit recovery; no source execution."""
import argparse
import ast
from collections import Counter
import hashlib
import io
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time

from tools.x514_import_index import canonical, digest, cpu, reverse_closures, forward_reference, receipts

REVS=("fcb36d947bab4c7904f3315152d7ed204c147e07","ebfaba9c03ee4a832a287de6f091e2309da761bc","808e0958701b3a5b39efe7e48355bb13c19cc9dd","d9d4e45ecc5cbf666399ddbf4236d8c4a283142f")
EXPECTED=(24,37,41,45)
CONTRACT=f"raw-import-v2:cpython-{sys.version_info.major}.{sys.version_info.minor}"
POINTS={"cache":81,"receipts":82,"commit":83}

def source(repo,rev):
    raw=subprocess.check_output(["git","-C",str(repo),"archive",rev,"src/smolagents","tests"])
    data={}
    with tarfile.open(fileobj=io.BytesIO(raw)) as t:
        for e in t:
            if not e.isfile() or not e.name.endswith(".py"):continue
            name=e.name.removeprefix("src/")[:-3]
            pkg=name.endswith("/__init__")
            module=(name[:-9] if pkg else name).replace("/",".")
            if module in data:raise ValueError("duplicate "+module)
            data[module]=(e.name,pkg,t.extractfile(e).read())
    assert len(data)==EXPECTED[REVS.index(rev)]
    return data

def declarations(raw):
    out=[]
    for x in ast.walk(ast.parse(raw)):
        if isinstance(x,ast.Import):
            out.extend((0,a.name,()) for a in x.names)
        elif isinstance(x,ast.ImportFrom):
            out.append((x.level,x.module or "",tuple(a.name for a in x.names)))
    return sorted(set(out))

def resolve(module,pkg,decl,modules):
    parts=module.split(".") if pkg else module.split(".")[:-1]
    out=set()
    for level,name,children in decl:
        if level:
            if level>len(parts):continue
            name=".".join(parts[:len(parts)-level+1]+([name] if name else []))
        if name in modules:out.add(name)
        out.update(name+"."+x for x in children if x!="*" and name+"."+x in modules)
    return sorted(out)

class Visitor(ast.NodeVisitor):
    def __init__(self):self.items=set()
    def visit_Import(self,node):
        for a in node.names:self.items.add((0,a.name,()))
    def visit_ImportFrom(self,node):
        self.items.add((node.level,node.module or "",tuple(a.name for a in node.names)))

def ref_resolve(module,pkg,decl,modules):
    out=set()
    for level,base,names in decl:
        if level:
            parent=module if pkg else module.rpartition(".")[0]
            for _ in range(level-1):
                parent=parent.rpartition(".")[0]
            if not parent:continue
            base=parent+("."+base if base else "")
        for candidate in [base]+[base+"."+n for n in names if n!="*"]:
            if candidate in modules:out.add(candidate)
    return sorted(out)

def manifest(data):
    return {m:[path,pkg,hashlib.sha256(raw).hexdigest()] for m,(path,pkg,raw) in data.items()}

def dbopen(path):
    db=sqlite3.connect(path)
    db.execute("PRAGMA foreign_keys=ON")
    return db

def init(path):
    db=dbopen(path)
    db.executescript("""
    CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1), desired TEXT, current TEXT);
    INSERT INTO state VALUES(1,NULL,NULL);
    CREATE TABLE cache(contract TEXT,sha TEXT,body TEXT,PRIMARY KEY(contract,sha));
    CREATE TABLE evidence(rev TEXT PRIMARY KEY,manifest TEXT,graph TEXT,decl TEXT);
    CREATE TABLE receipts(rev TEXT,target TEXT,body TEXT,PRIMARY KEY(rev,target),FOREIGN KEY(rev) REFERENCES evidence(rev));
    """)
    db.close()

def state(db):return tuple(db.execute("SELECT desired,current FROM state WHERE id=1").fetchone())
def announce(path,rev):
    with dbopen(path) as db:
        target,current=state(db)
        if (target,current)==(rev,rev):return
        db.execute("UPDATE state SET desired=?,current=NULL",(rev,))

def read(db,rev):
    return {m:json.loads(body) for m,body in db.execute("SELECT target,body FROM receipts WHERE rev=?",(rev,))}

def snap(path):
    db=dbopen(path)
    try:
        return {"state":state(db),"cache":dict(db.execute("SELECT sha,body FROM cache WHERE contract=?",(CONTRACT,))),
                "ev":list(db.execute("SELECT * FROM evidence ORDER BY rev")),
                "receipts":list(db.execute("SELECT * FROM receipts ORDER BY rev,target"))}
    finally:db.close()

def crash(point,at):
    if point==at:os._exit(POINTS[at])

def index(repo,path,rev,arm="durable",point="none"):
    db=dbopen(path)
    try:
        with db:
            db.execute("BEGIN IMMEDIATE")
            wanted,current=state(db)
            if wanted!=rev:return {"status":"hold","parses":0,"hits":0}
            if current==rev:return {"status":"already","parses":0,"hits":0}
            data=source(repo,rev)
            man=manifest(data)
            parses=hits=0
            decl={};memo={}
            for m,(_,pkg,raw) in sorted(data.items()):
                key=man[m][2]
                row=db.execute("SELECT body FROM cache WHERE contract=? AND sha=?",(CONTRACT,key)).fetchone() if arm=="durable" else None
                names=json.loads(row[0]) if row else memo.get(key)
                if names is None:
                    names=declarations(raw);parses+=1
                    if arm=="durable":db.execute("INSERT INTO cache VALUES(?,?,?)",(CONTRACT,key,canonical(names)))
                    else:memo[key]=names
                else:hits+=1
                decl[m]=names
            crash(point,"cache")
            graph={m:resolve(m,data[m][1],d,data) for m,d in decl.items()}
            md,gd=digest(man),digest(graph)
            rr=receipts(rev,md,gd,reverse_closures(graph))
            db.execute("INSERT INTO evidence VALUES(?,?,?,?)",(rev,md,gd,digest(decl)))
            db.executemany("INSERT INTO receipts VALUES(?,?,?)",((rev,m,canonical(r)) for m,r in rr.items()))
            crash(point,"receipts")
            db.execute("UPDATE state SET current=?",(rev,))
        crash(point,"commit")
        return {"status":"answer","parses":parses,"hits":hits}
    finally:db.close()

def reference(repo):
    result={}
    for rev in REVS:
        data=source(repo,rev);man=manifest(data)
        decl={}
        for m,(_,_,raw) in data.items():
            v=Visitor();v.visit(ast.parse(raw));decl[m]=sorted(v.items)
        graph={m:ref_resolve(m,data[m][1],d,data) for m,d in decl.items()}
        md,gd=digest(man),digest(graph)
        result[rev]={"man":man,"ev":(rev,md,gd,digest(decl)),"r":receipts(rev,md,gd,forward_reference(graph)),
                     "cache":{man[m][2]:canonical(d) for m,d in decl.items()}}
    return result

def audit(path,refs,revisions,current,desired,arm):
    s=snap(path)
    exp_cache={}
    for rev in revisions:exp_cache.update(refs[rev]["cache"])
    assert s["state"]==(desired,current)
    assert s["ev"]==sorted(refs[r]["ev"] for r in revisions)
    assert s["cache"]==(exp_cache if arm=="durable" else {})
    actual={(r,m):json.loads(body) for r,m,body in s["receipts"]}
    expected={(r,m):rec for r in revisions for m,rec in refs[r]["r"].items()}
    assert actual==expected
    return actual

def normal(repo,path,arm,refs):
    c0,w0=cpu(),time.perf_counter();init(path)
    stats=[];counts=Counter();stream=[];audit_cpu=0
    for i,rev in enumerate(REVS):
        announce(path,rev)
        a=cpu()
        audit(path,refs,REVS[:i],None,rev,arm)
        counts["gap"]+=1;audit_cpu+=cpu()-a
        x=index(repo,path,rev,arm)
        assert x["status"]=="answer"
        stats.append(x)
        a=cpu()
        actual=audit(path,refs,REVS[:i+1],rev,rev,arm)
        current={m:r for (v,m),r in actual.items() if v==rev}
        counts["exact"]+=len(current);stream.append(digest(current))
        for (v,m),r in actual.items():
            if v!=rev:
                assert r==refs[v]["r"][m] and r!=current.get(m)
                counts["stale"]+=1
                if m not in current:counts["deleted"]+=1
            else:
                gold=refs[rev]["r"][m]
                for key,bad in (("revision","bad"),("manifest","0"*64),("graph","0"*64),("target","bad"),("closure",r["closure"]+["not-a-module"])):
                    assert dict(r,**{key:bad})!=gold
                    counts["mutants"]+=1
        audit_cpu+=cpu()-a
    return dict(cpu=cpu()-c0-audit_cpu,wall_including_audit=time.perf_counter()-w0,audit_cpu=audit_cpu,
                counts=dict(counts),stats=stats,digest=digest(stream),db_bytes=path.stat().st_size)

def recovery(repo,dir,refs):
    results=[]
    for i,(prev,rev) in enumerate(zip(REVS,REVS[1:])):
        for point,exitcode in POINTS.items():
            path=dir/f"crash-{i}-{point}.db";init(path);announce(path,prev);index(repo,path,prev)
            announce(path,rev)
            before=snap(path)
            wrong=index(repo,path,prev);assert wrong["status"]=="hold" and snap(path)==before
            completed=subprocess.run([sys.executable,"-m","tools.x515_external_recovery","child",str(repo),str(path),rev,point],check=False)
            assert completed.returncode==exitcode
            if point=="commit":
                audit(path,refs,(prev,rev),rev,rev,"durable")
            else:
                assert snap(path)==before
                audit(path,refs,(prev,),None,rev,"durable")
            after=snap(path)
            retry=index(repo,path,rev)
            assert retry["status"]==("already" if point=="commit" else "answer")
            if point=="commit":assert snap(path)==after
            actual=audit(path,refs,(prev,rev),rev,rev,"durable")
            second=snap(path)
            assert index(repo,path,rev)["status"]=="already" and snap(path)==second
            results.append(dict(prev=prev,rev=rev,point=point,exit=completed.returncode,retry=retry["status"],
                                exact=len(actual),wrong_revision_held=True,idempotent=True))
    return results

def main():
    if sys.argv[1]=="child":
        _,_,repo,path,rev,point=sys.argv
        index(Path(repo),Path(path),rev,point=point)
        raise AssertionError("crash not reached")
    p=argparse.ArgumentParser();p.add_argument("repo",type=Path);p.add_argument("output",type=Path);args=p.parse_args()
    c=cpu();refs=reference(args.repo);refcpu=cpu()-c
    changes=[]
    for a,b in zip(REVS,REVS[1:]):
        d,e=refs[a]["man"],refs[b]["man"];shared=d.keys()&e.keys()
        changes.append(dict(added=len(e.keys()-d.keys()),removed=len(d.keys()-e.keys()),
                            changed=sum(d[m]!=e[m] for m in shared),
                            changed_closures=sum(refs[a]["r"][m]["closure"]!=refs[b]["r"][m]["closure"] for m in shared)))
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        passes=[{a:normal(args.repo,root/f"{i}-{a}.db",a,refs) for a in order} for i,order in enumerate((("direct","durable"),("durable","direct")))]
        crashresults=recovery(args.repo,root,refs)
    runs=[r for ps in passes for r in ps.values()]
    n=sum(EXPECTED);stale=sum(x*(len(REVS)-i-1) for i,x in enumerate(EXPECTED))
    gates=[True,all(r["counts"]["exact"]==n and r["counts"]["stale"]==stale and r["counts"]["mutants"]==5*n and r["counts"]["gap"]==4 for r in runs) and len({r["digest"] for r in runs})==1,
           len(crashresults)==9,all(x["idempotent"] and x["wrong_revision_held"] for x in crashresults),
           all(r["counts"]["deleted"]>0 for r in runs) and any(c["changed_closures"] for c in changes) and all(sum(s["hits"] for s in ps["durable"]["stats"][1:])>0 for ps in passes),
           all(ps["durable"]["cpu"]<=0.8*ps["direct"]["cpu"] for ps in passes)]
    obj=dict(revisions=REVS,contract=CONTRACT,passes=passes,changes=changes,crashes=crashresults,reference_cpu=refcpu,gates=gates)
    args.output.write_text(json.dumps(obj,indent=2)+"\n");print(json.dumps(obj,indent=2))

if __name__=="__main__":main()
