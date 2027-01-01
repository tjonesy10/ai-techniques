"""Two local databases, provider-first locking; not a remote protocol."""
from contextlib import closing
import os
import sqlite3
from pathlib import Path
from . import generation_effect_fixture as gen
from . import generation_receipt_fixture as receipt

SCHEMA="""
CREATE TABLE binding(k TEXT PRIMARY KEY,payload TEXT NOT NULL,revision INTEGER NOT NULL);
CREATE TABLE published(k TEXT PRIMARY KEY REFERENCES binding,generation INTEGER NOT NULL,
 revision INTEGER NOT NULL,payload TEXT NOT NULL,tag TEXT NOT NULL,read_revision INTEGER NOT NULL);
CREATE TRIGGER bind_update BEFORE UPDATE ON binding BEGIN SELECT RAISE(ABORT,'immutable binding'); END;
CREATE TRIGGER bind_delete BEFORE DELETE ON binding BEGIN SELECT RAISE(ABORT,'immutable binding'); END;
CREATE TRIGGER pub_update BEFORE UPDATE ON published BEGIN SELECT RAISE(ABORT,'immutable publication'); END;
CREATE TRIGGER pub_delete BEFORE DELETE ON published BEGIN SELECT RAISE(ABORT,'immutable publication'); END;
"""
def provision(local,provider,k):
    with closing(gen.connect(provider)) as p:
        row=p.execute("SELECT k,payload,revision FROM job WHERE k=? AND split_release=1 AND requires_auth=1 AND requires_admission=1",(k,)).fetchone()
        if row is None:raise ValueError("binding")
    with closing(gen.connect(local)) as l:
        l.execute("PRAGMA journal_mode=WAL");l.executescript(SCHEMA)
        l.execute("INSERT INTO binding VALUES(?,?,?)",row)

def open_existing(path,timeout):
    db=sqlite3.connect(Path(path).absolute().as_uri()+"?mode=rw",uri=True,isolation_level=None,timeout=timeout)
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("PRAGMA synchronous=FULL")
        return db
    except BaseException:
        db.close()
        raise

def publish(local,provider,k,expected,binary,evidence,crash="",*,timeout=8,locked=None):
    # Opening or locking unavailable authority must never create an empty store
    # or return a release. Other failures propagate, without a success receipt.
    try:
        return _publish(local,provider,k,expected,binary,evidence,crash,timeout,locked,None)
    except sqlite3.OperationalError:
        return "hold_unavailable"

def _publish(local,provider,k,expected,binary,evidence,crash,timeout,locked,source_evidence):
    """The provider's current grant lock spans consumer commit, after exact evidence."""
    with closing(open_existing(provider,timeout)) as p, closing(open_existing(local,timeout)) as l:
        p.execute("BEGIN IMMEDIATE")
        if locked is not None:locked()
        l.execute("BEGIN IMMEDIATE")
        source_bound=l.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='claim_source_binding'").fetchone() is not None
        if source_bound:
            if source_evidence is None:return "hold_source"
            intent,source_generation,source_digest,request=source_evidence[:4]
            if l.execute("SELECT intent FROM claim_source_binding WHERE k=?",(k,)).fetchone()!=(intent,):return "hold_source"
            if p.execute("SELECT request FROM contracts WHERE k=?",(k,)).fetchone()!=(request,):return "hold_source"
        elif source_evidence is not None:return "hold_source"
        inference_bound=l.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='claim_inference_binding'").fetchone() is not None
        inference=source_evidence[4] if source_evidence is not None and len(source_evidence)==5 else None
        if inference_bound:
            if inference is None or not source_bound:return "hold_inference"
            if l.execute("SELECT receipt_digest FROM claim_inference_binding WHERE k=?",(k,)).fetchone()!=(inference,):return "hold_inference"
        elif inference is not None:return "hold_inference"
        job=p.execute("SELECT payload,revision,cap,generation,requires_auth,split_release,requires_admission FROM job WHERE k=?",(k,)).fetchone()
        if job is None or job[4:]!=(1,1,1) or not gen.admitted(p,k):return "hold"
        payload,rev,cap,generation=job[:4]
        if generation!=expected:return "stale"
        if l.execute("SELECT payload,revision FROM binding WHERE k=?",(k,)).fetchone()!=(payload,rev):return "hold"
        authority=p.execute("SELECT revision,read_ok,write_ok FROM authority WHERE k=?",(k,)).fetchone()
        if authority is None:return "hold"
        current,read,write=authority
        observed=p.execute("SELECT revision,payload,status FROM attempts WHERE k=? AND generation=?",(k,generation)).fetchone()
        status=observed[2] if observed else "missing"
        effect=p.execute("SELECT revision,payload,commit_revision,commit_write FROM effects WHERE k=? AND generation=?",(k,generation)).fetchone()
        bound=observed==(rev,payload,"committed") and effect==(rev,payload,rev,1)
        auth=bound and receipt.authenticate(p,(1,k,generation,rev,payload,"committed"),evidence)
        decision=gen.gate(binary,"pending",cap-generation,current==rev,bool(read),bool(write),status,bound,auth)
        if decision!="release":return "hold"
        new=(k,generation,rev,payload,evidence[-1],current)
        prior=l.execute("SELECT k,generation,revision,payload,tag,read_revision FROM published WHERE k=?",(k,)).fetchone()
        if prior is not None:
            if source_bound and l.execute("SELECT intent FROM claim_source_receipt WHERE k=?",(k,)).fetchone()!=(intent,):return "hold_source"
            if inference_bound and l.execute("SELECT receipt_digest FROM claim_inference_receipt WHERE k=?",(k,)).fetchone()!=(inference,):return "hold_inference"
            return "replay" if prior==new else "hold"
        l.execute("INSERT INTO published VALUES(?,?,?,?,?,?)",new)
        if source_bound:
            l.execute("INSERT INTO claim_source_receipt VALUES(?,?,?,?)",(k,intent,source_generation,source_digest))
        if inference_bound:
            l.execute("INSERT INTO claim_inference_receipt VALUES(?,?)",(k,inference))
        if crash=="before":os._exit(94)
        l.execute("COMMIT")
        if crash=="after":os._exit(95)
        p.execute("COMMIT")
        return "first"
