"""Measure Git object-identity declaration reuse; inspect data, do not run source."""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tarfile
import tempfile
import time

from tools.x514_import_index import canonical, digest, cpu, reverse_closures, forward_reference, receipts
from tools.x515_external_recovery import declarations, resolve, Visitor, ref_resolve, CONTRACT

COHORTS = {
    "lab": (("5e8c48dc6315367a4fe3e1cbc586f180996b5db8", "beb5d90cc08c4c441a83dd2a0430ee6f00654141", "4a6e77021ac192b0a2d316b570958f5e06d6151e", "dd1d108c2861da8ff1845f4926898c973d9a9fc2"), ("src", "tools", "tests", "benchmarks", "runtime")),
    "external": (("f68ee35967da5c9051a0a9d94af6ac9ca06dafc2", "f98f5895d4f00000f068a44a9ef6423012570de5", "4e18069c716ee92125bc5aff9d8cdca85a0230f2", "827964d923316b44c5492b26a920ade335ecd589"), ("src/smolagents", "tests")),
}


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def oid(raw):
    return hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()


def module(path, cohort):
    p = path.removeprefix("src/") if cohort == "external" else path
    p = p[:-3]
    pkg = p.endswith("/__init__")
    return (p[:-9] if pkg else p).replace("/", "."), pkg


def tree(repo, rev, paths, cohort):
    out = {}
    assert git(repo, "rev-parse", "--show-object-format").strip() == b"sha1"
    for line in git(repo, "ls-tree", "-r", "-z", rev, "--", *paths).split(b"\0"):
        if not line:
            continue
        meta, name = line.split(b"\t", 1)
        mode, kind, key = meta.split()
        if mode not in (b"100644", b"100755") or kind != b"blob" or not name.endswith(b".py"):
            continue
        name = name.decode()
        m, pkg = module(name, cohort)
        if m in out:
            raise ValueError("module collision")
        out[m] = (name, pkg, key.decode())
    return out


def batch(repo, keys):
    keys = sorted(set(keys))
    if not keys:
        return {}
    buf = io.BytesIO(git_input(repo, keys))
    out = {}
    for key in keys:
        actual, kind, n = buf.readline().rstrip(b"\n").split()
        raw = buf.read(int(n))
        if actual.decode() != key or kind != b"blob" or len(raw) != int(n) or buf.read(1) != b"\n" or oid(raw) != key:
            raise ValueError("invalid blob")
        out[key] = raw
    if buf.read():
        raise ValueError("extra batch data")
    return out


def git_input(repo, keys):
    return subprocess.check_output(["git", "-C", str(repo), "cat-file", "--batch"], input=("".join(k+"\n" for k in keys)).encode())


def assemble(rev, meta, facts, reference=False):
    man = {m: [path, pkg, key, facts[key][0]] for m, (path, pkg, key) in meta.items()}
    decl = {m: facts[key][1] for m, (_, _, key) in meta.items()}
    graph = {m: (ref_resolve if reference else resolve)(m, meta[m][1], d, meta) for m, d in decl.items()}
    rr = receipts(rev, digest(man), digest(graph), (forward_reference if reference else reverse_closures)(graph))
    return dict(manifest=man, declarations=decl, graph=graph, receipts=rr)


def oracle(repo, rev, paths, cohort):
    meta, facts = {}, {}
    with tarfile.open(fileobj=io.BytesIO(git(repo,"archive",rev,*paths))) as archive:
        for e in archive:
            if not e.isfile() or not e.name.endswith(".py"):
                continue
            raw = archive.extractfile(e).read()
            key = oid(raw)
            m, pkg = module(e.name, cohort)
            if m in meta:
                raise ValueError("archive duplicate")
            meta[m] = (e.name, pkg, key)
            v = Visitor()
            v.visit(ast.parse(raw))
            facts[key] = (hashlib.sha256(raw).hexdigest(), sorted(v.items))
    assert meta == tree(repo, rev, paths, cohort), "archive/tree source mismatch"
    return assemble(rev, meta, facts, reference=True)


def initialize(db):
    db.execute("CREATE TABLE cache(contract TEXT,k TEXT,body TEXT,checksum TEXT,PRIMARY KEY(contract,k))")


def lookup(db, key):
    row = db.execute("SELECT body,checksum FROM cache WHERE contract=? AND k=?", (CONTRACT,key)).fetchone()
    if row is None:
        return None
    if hashlib.sha256(row[0].encode()).hexdigest() != row[1]:
        raise ValueError("cache checksum mismatch")
    return json.loads(row[0])


def save(db, key, fact):
    body = canonical(fact)
    db.execute("INSERT INTO cache VALUES(?,?,?,?)",(CONTRACT,key,body,hashlib.sha256(body.encode()).hexdigest()))


def run_stage(repo, rev, paths, cohort, arm, db):
    t0, w0 = cpu(), time.perf_counter()
    meta = tree(repo,rev,paths,cohort)
    keys = sorted({k for _,_,k in meta.values()})
    facts = {}
    with db:
        if arm == "oid":
            for key in keys:
                old = lookup(db,key)
                if old is not None:
                    facts[key] = old
        raw_blobs = batch(repo, set(keys)-facts.keys())
        parses = 0
        for key, raw in raw_blobs.items():
            sha = hashlib.sha256(raw).hexdigest()
            old = lookup(db,sha) if arm=="sha" else None
            if old is None:
                fact = [sha, declarations(raw)]
                parses += 1
                if arm!="direct":
                    save(db, key if arm=="oid" else sha, fact)
            else:
                fact = old
            facts[key] = fact
        result = assemble(rev,meta,facts)
    stats = dict(files=len(meta), unique=len(keys), blobs=len(raw_blobs), bytes=sum(map(len,raw_blobs.values())), parses=parses, cpu=cpu()-t0, wall=time.perf_counter()-w0)
    return result, stats


def run_stream(repo, cohort, arm, path, refs):
    revs, paths = COHORTS[cohort]
    t0,w0=cpu(),time.perf_counter()
    db=sqlite3.connect(path);initialize(db);db.commit()
    init_cpu,init_wall=cpu()-t0,time.perf_counter()-w0
    stages=[]; previous={}; counts=dict(exact=0,stale=0,mutants=0); hashes=[]
    for rev in revs:
        res,stat=run_stage(repo,rev,paths,cohort,arm,db)
        # canonical comparison normalizes JSON tuple/list types, independent extraction.
        assert canonical(res)==canonical(refs[rev])
        rr=res["receipts"];gold=refs[rev]["receipts"]
        counts["exact"]+=len(rr)
        for m,r in previous.items():
            assert r!=rr.get(m)
            counts["stale"]+=1
        for m,r in rr.items():
            for key,value in (("revision","invalid"),("manifest","0"*64),("graph","0"*64),("target","invalid"),("closure",r["closure"]+["!invalid"])):
                assert dict(r,**{key:value})!=gold[m]
                counts["mutants"]+=1
        previous=rr;hashes.append(digest(res));stages.append(stat)
    t0,w0=cpu(),time.perf_counter()
    db.close()
    return dict(stages=stages,cpu=init_cpu+(cpu()-t0)+sum(s["cpu"] for s in stages),wall=init_wall+(time.perf_counter()-w0)+sum(s["wall"] for s in stages),bytes=sum(s["bytes"] for s in stages),parses=sum(s["parses"] for s in stages),db_bytes=path.stat().st_size,counts=counts,digest=digest(hashes))


def corrupt(repo,cohort,path):
    revs,paths=COHORTS[cohort]
    db=sqlite3.connect(path);initialize(db)
    run_stage(repo,revs[0],paths,cohort,"oid",db)
    key=db.execute("SELECT k FROM cache ORDER BY k LIMIT 1").fetchone()[0]
    db.execute("UPDATE cache SET body='[]' WHERE k=?",(key,));db.commit()
    try:
        run_stage(repo,revs[0],paths,cohort,"oid",db)
    except ValueError as e:
        assert str(e)=="cache checksum mismatch"
        return True
    finally:
        db.close()
    return False


def main():
    p=argparse.ArgumentParser();p.add_argument("lab",type=Path);p.add_argument("external",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    streams={};oracle_cpu={};corruptions={}
    with tempfile.TemporaryDirectory() as t:
        directory=Path(t)
        for cohort,repo in (("lab",a.lab),("external",a.external)):
            revs,paths=COHORTS[cohort]
            start=cpu()
            refs={rev:oracle(repo,rev,paths,cohort) for rev in revs}
            oracle_cpu[cohort]=cpu()-start
            streams[cohort]=[]
            for i,order in enumerate((("direct","sha","oid"),("oid","sha","direct"))):
                results={arm:run_stream(repo,cohort,arm,directory/f"{cohort}-{i}-{arm}.db",refs) for arm in order}
                assert len({r["digest"] for r in results.values()})==1
                streams[cohort].append(results)
            assert streams[cohort][0]["direct"]["digest"]==streams[cohort][1]["direct"]["digest"]
            corruptions[cohort]=corrupt(repo,cohort,directory/f"{cohort}-corrupt.db")
    economic=all(r["oid"]["bytes"]<=.60*r["sha"]["bytes"] and r["oid"]["cpu"]<=.8*r["sha"]["cpu"] and r["oid"]["cpu"]<r["direct"]["cpu"] for r in streams["lab"]) and all(r["oid"]["cpu"]<=1.1*r["sha"]["cpu"] and r["oid"]["cpu"]<r["direct"]["cpu"] for r in streams["external"])
    report=dict(streams=streams,oracle_cpu=oracle_cpu,corruptions=corruptions,gates=[True,True,True,all(corruptions.values()),economic])
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:[{arm:{x:round(v[x],5) for x in ("cpu","wall","bytes","parses","db_bytes")} for arm,v in group.items()} for group in values] for k,values in streams.items()},indent=2))
    print(report["gates"])

if __name__=="__main__":
    main()
