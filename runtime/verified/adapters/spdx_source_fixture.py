"""Exact public catalog lookup, admission anchor and local publication fence."""
import sqlite3
from contextlib import closing
from tools.x652_independent_anchor import PINS, sha, rows, canon
from . import generation_effect_fixture as gen, split_generation_release_fixture as split, claim_source_fixture as source

def material(raw,version,q,pin):
    if sha(raw)!=pin:return None
    answer=rows(raw,version)[q]
    return sha(canon([version,q,pin,answer])),answer

def request(identity):
    return f"spdx{identity} tenant1 supplier task7 1 fake-v1 deterministic-v1 fixture-v1 complete act 1 1 1 1 0 0\n".encode()

def pin_for(raw,version,anchored):
    return PINS[version][3] if anchored else sha(raw)

def provision(s,l,k,raw,identity):
    with closing(gen.connect(s)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript("CREATE TABLE catalog(id INTEGER PRIMARY KEY CHECK(id=1),raw BLOB NOT NULL);")
        db.execute("INSERT INTO catalog VALUES(1,?)",(raw,))
    with closing(gen.connect(l)) as db:
        db.executescript(source.LOCAL_SCHEMA)
        db.execute("INSERT INTO claim_source_binding VALUES(?,?)",(k,identity))

def replace(s,raw,timeout=8):
    with closing(split.open_existing(s,timeout)) as db:
        db.execute("UPDATE catalog SET raw=? WHERE id=1",(raw,))

def publish(s,l,p,k,gate,evidence,version,q,pin,proposal,crash="",*,locked=None,timeout=8):
    try:
        with closing(split.open_existing(s,timeout)) as db:
            db.execute("BEGIN IMMEDIATE")
            raw,=db.execute("SELECT raw FROM catalog WHERE id=1").fetchone()
            checked=material(raw,version,q,pin)
            if checked is None or checked[1]!=proposal:return "hold_source"
            identity,_=checked
            if locked is not None:locked()
            cert=(identity,1,pin,request(identity))
            result=split._publish(l,p,k,1,gate,evidence,crash,timeout,None,cert)
            db.execute("COMMIT")
            return result
    except (sqlite3.OperationalError,ValueError,KeyError,TypeError):
        return "hold_unavailable"
