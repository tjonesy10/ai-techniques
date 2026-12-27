"""Single-host durability adapter for pure Rust fixture evaluation, not a tool gateway."""
import hashlib
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile

SCHEMA = """
CREATE TABLE IF NOT EXISTS runs(
 tenant TEXT NOT NULL, scope TEXT NOT NULL, task TEXT NOT NULL,
 revision TEXT NOT NULL, run_id TEXT NOT NULL, graph BLOB NOT NULL,
 request BLOB NOT NULL, evaluator_sha TEXT NOT NULL, trace BLOB NOT NULL,
 steps INTEGER NOT NULL CHECK(steps>=0), calls INTEGER NOT NULL CHECK(calls>=0),
 units INTEGER NOT NULL CHECK(units>=0),
 PRIMARY KEY(tenant,scope,task,revision,run_id)
) WITHOUT ROWID;
CREATE TRIGGER IF NOT EXISTS immutable_update BEFORE UPDATE ON runs
BEGIN SELECT RAISE(ABORT,'immutable fixture receipt'); END;
CREATE TRIGGER IF NOT EXISTS immutable_delete BEFORE DELETE ON runs
BEGIN SELECT RAISE(ABORT,'immutable fixture receipt'); END;
"""

def execute(db, binary, graph, request, boundary):
    fields = request.decode("ascii").split()
    if len(fields) != 16 or request != (" ".join(fields)+"\n").encode("ascii"):
        raise ValueError("noncanonical request")
    if len(graph)>16384 or len(request)>4096 or not fields[4].isdigit() or str(int(fields[4]))!=fields[4] or int(fields[4])>=2**64:
        raise ValueError("fixture bounds")
    key=tuple(fields[1:5])+(fields[0],)
    fingerprint=hashlib.sha256(pathlib.Path(binary).read_bytes()).hexdigest()
    con=sqlite3.connect(db, timeout=5, isolation_level=None)
    try:
        con.execute("PRAGMA synchronous=FULL")
        con.executescript(SCHEMA)
        con.execute("BEGIN IMMEDIATE")
        row=con.execute("SELECT graph,request,evaluator_sha,trace,steps,calls,units FROM runs WHERE tenant=? AND scope=? AND task=? AND revision=? AND run_id=?",key).fetchone()
        if row is not None:
            con.execute("ROLLBACK")
            if row[:3] != (graph,request,fingerprint):
                return {"status":"conflict"}
            return {"status":"replay","trace":row[3].decode(),"cost":list(row[4:])}
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/"graph.ir"
            p.write_bytes(graph)
            trace=subprocess.run([binary,str(p)], input=request, capture_output=True, timeout=10,check=True).stdout
        parts=trace.decode("ascii").rstrip("\n").split("\t")
        if parts[0]!=fields[0] or len(parts) not in (2,8) or trace.count(b"\n")!=1:
            raise ValueError("malformed evaluator trace")
        cost=[0,0,0] if len(parts)==2 else [int(x) for x in parts[3:6]]
        if any(v<0 or v>64 for v in cost):
            raise ValueError("invalid modeled charge")
        con.execute("INSERT INTO runs VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(*key,graph,request,fingerprint,trace,*cost))
        if boundary=="before":os._exit(71)
        con.execute("COMMIT")
        if boundary=="after":os._exit(72)
        return {"status":"fresh","trace":trace.decode(),"cost":cost}
    finally:
        con.close()

if __name__=="__main__":
    db,binary,graph_path,mode=sys.argv[1:]
    if mode not in ("normal","before","after"):raise ValueError("boundary")
    print(json.dumps(execute(db,binary,pathlib.Path(graph_path).read_bytes(),sys.stdin.buffer.read(4097),mode),sort_keys=True))
