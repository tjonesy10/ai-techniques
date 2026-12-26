"""Transactional mock world-model receipts under real process exits; no external effects."""
from __future__ import annotations
import argparse
import copy
import hashlib
import json
import os
import sqlite3
import resource
import tempfile
import time
from pathlib import Path
from tools.x319_bfcl_filesystem_replay import (
    FlatFS, READ, MUTATE, Unsupported, digest, load_reference, load_dialogues, parse_call, reference_snapshot,
)

def encode(value):
    return json.dumps(value,ensure_ascii=False,separators=(",",":"))

def restore(snapshot):
    name,cwd,rows=snapshot
    fs=FlatFS.__new__(FlatFS)
    fs.rootname=name
    fs.cwd=tuple(cwd)
    fs.nodes={tuple(p):v for p,v in rows}
    if fs.snapshot()!=snapshot:raise ValueError("invalid checkpoint")
    return fs

def connect(path):
    db=sqlite3.connect(path,timeout=3,isolation_level=None)
    db.execute("PRAGMA synchronous=FULL")
    return db

def create(path,initial):
    with connect(path) as db:
        db.executescript("""
          CREATE TABLE head(singleton INTEGER PRIMARY KEY CHECK(singleton=1), rev INTEGER NOT NULL,
            snapshot TEXT NOT NULL, digest TEXT NOT NULL);
          CREATE TABLE receipt(id TEXT PRIMARY KEY, prior_rev INTEGER NOT NULL UNIQUE,
            action TEXT NOT NULL, result TEXT NOT NULL, before_digest TEXT NOT NULL, after_digest TEXT NOT NULL);
        """)
        s=FlatFS(initial).snapshot()
        db.execute("INSERT INTO head VALUES(1,0,?,?)",(encode(s),digest(s)))

def head(db):
    rev,raw,hash_=db.execute("SELECT rev,snapshot,digest FROM head").fetchone()
    state=json.loads(raw)
    if digest(state)!=hash_: raise ValueError("checkpoint digest incorrect")
    return rev,state,hash_

def apply(path,event_id,expect_rev,action,crash=None):
    """Durably linearize one oracle mock operation; duplicate returns historical receipt."""
    db=connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        rev,state,before=head(db)
        old=db.execute("SELECT prior_rev,action,result,before_digest,after_digest FROM receipt WHERE id=?",(event_id,)).fetchone()
        ar=encode(action)
        if old is not None:
            db.execute("ROLLBACK")
            if old[0]!=expect_rev or old[1]!=ar: return {"status":"conflict"}
            return {"status":"duplicate","result":json.loads(old[2]),"before":old[3],"after":old[4]}
        if rev!=expect_rev:
            db.execute("ROLLBACK")
            return {"status":"stale"}
        fs=restore(state)
        result=fs.operation(*action)
        new=fs.snapshot();after=digest(new)
        db.execute("INSERT INTO receipt VALUES(?,?,?,?,?,?)",(event_id,rev,ar,encode(result),before,after))
        if crash=="after_receipt":os._exit(91)
        db.execute("UPDATE head SET rev=?,snapshot=?,digest=? WHERE singleton=1",(rev+1,encode(new),after))
        if crash=="after_head":os._exit(92)
        db.execute("COMMIT")
        if crash=="after_commit":os._exit(93)
        return {"status":"committed","result":result,"before":before,"after":after}
    finally:
        db.close()

def force_exit(path,id_,rev,action,crash):
    pid=os.fork()
    if pid==0:
        try:
            apply(path,id_,rev,action,crash)
        except BaseException:
            os._exit(120)
        os._exit(121)
    _,status=os.waitpid(pid,0)
    assert os.WIFEXITED(status)
    code=os.WEXITSTATUS(status)
    assert code=={"after_receipt":91,"after_head":92,"after_commit":93}[crash]
    return code

def verify_db(path,expected_rev,expected_state):
    with connect(path) as db:
        rev,actual,hash_=head(db)
        size=db.execute("SELECT COUNT(*) FROM receipt").fetchone()[0]
        assert rev==size==expected_rev
        assert actual==expected_state
        return hash_

def audit_chain(path,initial,reference_type,directory):
    """Reconstruct every stored receipt from pinned source initial state via reference tree."""
    ref=reference_type();ref._load_scenario(initial)
    with connect(path) as db:
        stored=db.execute("SELECT id,prior_rev,action,result,before_digest,after_digest FROM receipt ORDER BY prior_rev").fetchall()
        for expected_rev,row in enumerate(stored):
            id_,rev,act,result,before,after=row
            assert rev==expected_rev
            assert digest(reference_snapshot(ref,directory))==before
            name,args=json.loads(act)
            assert name in READ | MUTATE and type(args) is dict
            expected=getattr(ref,name)(**args)
            assert expected==json.loads(result)
            assert digest(reference_snapshot(ref,directory))==after
        rev,state,hash_=head(db)
        assert rev==len(stored) and state==reference_snapshot(ref,directory)
        return len(stored)

def experiment(source,output):
    cls,directory=load_reference(source)
    totals={"dialogues":0,"calls":0,"after_receipt_crashes":0,"after_head_crashes":0,"after_commit_crashes":0,
            "duplicate_exact":0,"conflict_rejected":0,"stale_rejected":0,"chain_verified":0,"blind_retry_bad_result":0,
            "blind_retry_bad_state":0,"checkpoint_corruption_rejected":0,"receipt_corruption_rejected":0,
            "database_bytes":0,"logical_action_bytes":0,"logical_receipt_bytes":0}
    rows=[];stops=[]
    start=time.perf_counter()
    cpu_start=time.process_time()
    child_start=resource.getrusage(resource.RUSAGE_CHILDREN)
    with tempfile.TemporaryDirectory(prefix="x321-mock-state-") as td:
        for ident,initial,turns in load_dialogues(source):
            totals["dialogues"]+=1
            ref=cls();ref._load_scenario(initial)
            path=Path(td)/(ident+".sqlite")
            create(path,initial)
            rev=0;stopped=False
            for turn,calls in enumerate(turns):
                if stopped:break
                for step,raw in enumerate(calls):
                    try:
                        name,args=parse_call(raw,cls)
                        action=[name,args]
                        oldstate=reference_snapshot(ref,directory)
                        flat=restore(oldstate)
                        expected_flat=flat.operation(*action)
                        expected=getattr(ref,name)(**args)
                        expected_state=reference_snapshot(ref,directory)
                        assert expected==expected_flat and flat.snapshot()==expected_state
                    except (Unsupported,AttributeError,TypeError,SyntaxError) as exc:
                        stops.append([ident,turn,step,type(exc).__name__]);stopped=True;break
                    # Each action sees exactly one of three exit locations (rotated across all calls).
                    crash=("after_receipt","after_head","after_commit")[totals["calls"]%3]
                    event_id=digest([ident,turn,step])
                    force_exit(path,event_id,rev,action,crash)
                    totals[crash+"_crashes"]+=1
                    committed=crash=="after_commit"
                    verify_db(path,rev+int(committed),expected_state if committed else oldstate)
                    response=apply(path,event_id,rev,action)
                    assert response["status"]==("duplicate" if committed else "committed")
                    assert response["result"]==expected and response["before"]==digest(oldstate) and response["after"]==digest(expected_state)
                    verify_db(path,rev+1,expected_state)
                    duplicate=apply(path,event_id,rev,action)
                    assert duplicate=={**response,"status":"duplicate"}
                    totals["duplicate_exact"]+=1
                    # Same id with changed action is a conflict; a new event at old rev is stale.
                    assert apply(path,event_id,rev,["pwd",{}] if name!="pwd" else ["ls",{"a":False}])=={"status":"conflict"}
                    assert apply(path,event_id+"-stale",rev,action)=={"status":"stale"}
                    totals["conflict_rejected"]+=1;totals["stale_rejected"]+=1
                    verify_db(path,rev+1,expected_state)
                    # A blind retry from post-effect state can change result/state even if first action succeeded.
                    blind=restore(expected_state)
                    try:
                        repeat=blind.operation(*action)
                        wrong_result=repeat!=expected
                        wrong_state=blind.snapshot()!=expected_state
                    except (Unsupported,TypeError,AttributeError):
                        wrong_result=True;wrong_state=False
                    totals["blind_retry_bad_result"]+=wrong_result
                    totals["blind_retry_bad_state"]+=wrong_state
                    totals["logical_action_bytes"]+=len(encode(action).encode())
                    totals["logical_receipt_bytes"]+=len(encode(response).encode())
                    totals["calls"]+=1;rev+=1
                    rows.append({"id":ident,"turn":turn,"step":step,"op":name,"event_id":event_id,"prior_rev":rev-1,
                                 "crash":crash,"before":digest(oldstate),"after":digest(expected_state),"result":digest(expected),
                                 "blind_bad_result":wrong_result,"blind_bad_state":wrong_state})
            totals["chain_verified"]+=audit_chain(path,initial,cls,directory)
            totals["database_bytes"]+=path.stat().st_size
            # Single-field corruption (not malicious re-signing). Both checks must fail.
            with connect(path) as db:
                db.execute("UPDATE head SET digest=?",("0"*64,))
            try:verify_db(path,rev,reference_snapshot(ref,directory))
            except ValueError:totals["checkpoint_corruption_rejected"]+=1
            else:raise AssertionError("corrupt checkpoint accepted")
            with connect(path) as db:
                db.execute("UPDATE head SET digest=?",(digest(reference_snapshot(ref,directory)),))
                if rev:db.execute("UPDATE receipt SET after_digest=? WHERE prior_rev=0",("0"*64,))
            if rev:
                try:audit_chain(path,initial,cls,directory)
                except AssertionError:totals["receipt_corruption_rejected"]+=1
                else:raise AssertionError("corrupt receipt accepted")
    gates={"coverage":totals["calls"]>=150 and totals["dialogues"]==50,
           "all_crash_windows":min(totals[x+"_crashes"] for x in ("after_receipt","after_head","after_commit"))>=40,
           "exact_duplicate":totals["duplicate_exact"]==totals["calls"],
           "conflict_and_stale":totals["conflict_rejected"]==totals["stale_rejected"]==totals["calls"],
           "reference_chain":totals["chain_verified"]==totals["calls"],
           "corrupt_checkpoints":totals["checkpoint_corruption_rejected"]==50,
           "corrupt_receipts":totals["receipt_corruption_rejected"]>=40,
           "blind_failure":totals["blind_retry_bad_result"]>=15 and totals["blind_retry_bad_state"]>=1}
    cpu_s=time.process_time()-cpu_start
    child_end=resource.getrusage(resource.RUSAGE_CHILDREN)
    child_cpu_s=child_end.ru_utime+child_end.ru_stime-child_start.ru_utime-child_start.ru_stime
    output.mkdir(parents=True,exist_ok=True)
    (output/"rows.jsonl").write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in rows))
    (output/"report.json").write_text(json.dumps({"counts":totals,"gates":gates,"stops":stops,"wall_s":time.perf_counter()-start,"parent_cpu_s":cpu_s,"child_cpu_s":child_cpu_s},indent=2)+"\n")
    print(json.dumps({"counts":totals,"gates":gates}))

if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--output",type=Path,required=True);a=p.parse_args();experiment(a.source,a.output)
