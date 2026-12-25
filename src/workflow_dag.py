"""Durable receipt cache for a pure, explicitly declared task DAG."""
import hashlib
import json
import os
import sqlite3

STAGES = (
    ("units", ("quantity",)),
    ("price", ("unit_price",)),
    ("subtotal", ("units", "price")),
    ("tax", ("subtotal", "tax_rate")),
    ("decision", ("subtotal", "limit")),
    ("report", ("subtotal", "tax", "decision")),
)
INPUTS = {"quantity": 3, "unit_price": 100, "tax_rate": 10, "limit": 350, "note": 0}
MODES = ("receipt_only", "global_revision", "scoped_revision")


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"))


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def connect(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("PRAGMA synchronous=FULL")
    return db


def initialize(path):
    with connect(path) as db:
        db.executescript("""
        CREATE TABLE facts(name TEXT PRIMARY KEY,value INTEGER NOT NULL,rev INTEGER NOT NULL);
        CREATE TABLE meta(singleton INTEGER PRIMARY KEY CHECK(singleton=1),
                          revision INTEGER NOT NULL,epoch INTEGER NOT NULL,active INTEGER NOT NULL);
        CREATE TABLE receipts(stage TEXT NOT NULL,key TEXT NOT NULL,output TEXT NOT NULL,
                              PRIMARY KEY(stage,key));
        CREATE TABLE effects(op TEXT PRIMARY KEY, epoch INTEGER NOT NULL,report_key TEXT NOT NULL,
                             output TEXT NOT NULL);
        """)
        db.executemany("INSERT INTO facts VALUES(?,?,0)", INPUTS.items())
        db.execute("INSERT INTO meta VALUES(1,0,0,1)")


def change(path, updates, goal=None):
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        for name, value in updates.items():
            c = db.execute("UPDATE facts SET value=?,rev=rev+1 WHERE name=?", (value,name))
            if not c.rowcount:
                db.rollback()
                raise ValueError(name)
        if updates or goal is not None:
            db.execute("UPDATE meta SET revision=revision+1")
        if goal is not None:
            db.execute("UPDATE meta SET epoch=epoch+1,active=?", (int(goal),))
        db.commit()


def compute(stage, values):
    if stage in ("units", "price"):
        return values[0]
    if stage == "subtotal":
        return values[0] * values[1]
    if stage == "tax":
        return values[0] * values[1] // 100
    if stage == "decision":
        return values[0] <= values[1]
    if stage == "report":
        return {"subtotal": values[0], "tax": values[1], "approved": values[2]}
    raise ValueError(stage)


def snapshot(db, mode):
    revision, epoch, active = db.execute("SELECT revision,epoch,active FROM meta").fetchone()
    keys = {n: digest([n,r]) for n,v,r in db.execute("SELECT * FROM facts")}
    for stage, deps in STAGES:
        if mode == "receipt_only":
            keys[stage] = digest([stage,1])
        elif mode == "global_revision":
            keys[stage] = digest([stage,1,revision])
        elif mode == "scoped_revision":
            keys[stage] = digest([stage,1,[keys[d] for d in deps]])
        else:
            raise ValueError(mode)
    return keys, epoch, active


def run(path, mode, crash=None):
    """Each pure stage is cached atomically. Re-read current facts/revisions on each resume.

    A single consistent write transaction per stage, and a consistent final snapshot;
    if inputs change during the sequence callers retry rather than return mixed output.
    """
    rows = []
    with connect(path) as db:
        for stage, deps in STAGES:
            db.execute("BEGIN IMMEDIATE")
            keys,_,_ = snapshot(db,mode)
            key = keys[stage]
            found = db.execute("SELECT output FROM receipts WHERE stage=? AND key=?",(stage,key)).fetchone()
            if found is None:
                vals = []
                for dep in deps:
                    if dep in INPUTS:
                        vals.append(db.execute("SELECT value FROM facts WHERE name=?",(dep,)).fetchone()[0])
                    else:
                        dep_row = db.execute("SELECT output FROM receipts WHERE stage=? AND key=?",(dep,keys[dep])).fetchone()
                        if dep_row is None:
                            db.rollback()
                            return {"status":"retry","stages":rows}
                        vals.append(json.loads(dep_row[0]))
                value = compute(stage, vals)
                db.execute("INSERT INTO receipts VALUES(?,?,?)",(stage,key,canonical(value)))
                outcome = "computed"
            else:
                value = json.loads(found[0])
                outcome = "reused"
            if crash == (stage,"before"):
                os._exit(31)
            db.commit()
            if crash == (stage,"after"):
                os._exit(32)
            rows.append({"stage":stage,"key":key,"outcome":outcome,"value":value})
        db.execute("BEGIN IMMEDIATE")
        keys,epoch,active = snapshot(db,mode)
        final = db.execute("SELECT output FROM receipts WHERE stage='report' AND key=?",(keys["report"],)).fetchone()
        db.commit()
        if final is None:
            return {"status":"retry","stages":rows}
        return {"status":"ready","stages":rows,"key":keys["report"],"epoch":epoch,"active":bool(active),"report":json.loads(final[0])}


def release(path, mode, op, proposal):
    """Synthetic local release; historical receipt replay is not a new effect."""
    with connect(path) as db:
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT epoch,report_key,output FROM effects WHERE op=?",(op,)).fetchone()
        binding = (proposal["epoch"],proposal["key"],canonical(proposal["report"]))
        if old is not None:
            db.rollback()
            return "replay" if old == binding else "collision"
        keys,epoch,active = snapshot(db,mode)
        receipt = db.execute("SELECT output FROM receipts WHERE stage='report' AND key=?",(keys["report"],)).fetchone()
        if not active or epoch != proposal["epoch"] or keys["report"] != proposal["key"] or receipt is None or receipt[0] != binding[2]:
            db.rollback()
            return "blocked"
        db.execute("INSERT INTO effects VALUES(?,?,?,?)",(op,*binding))
        db.commit()
        return "released"
