"""Trusted local source fencing. Three SQLite files; not a remote protocol."""
import json,sqlite3
from contextlib import closing
from tools import claim_expression as ce
from tools.x645_claim_intent import resolve_again
from . import generation_effect_fixture as gen, split_generation_release_fixture as split

SOURCE_SCHEMA="""
CREATE TABLE source(id INTEGER PRIMARY KEY CHECK(id=1),generation INTEGER NOT NULL CHECK(generation>0),points TEXT NOT NULL);
CREATE TRIGGER generation_step BEFORE UPDATE ON source WHEN NEW.generation!=OLD.generation+1 BEGIN SELECT RAISE(ABORT,'source generation'); END;
CREATE TRIGGER source_delete BEFORE DELETE ON source BEGIN SELECT RAISE(ABORT,'source deletion'); END;
"""
LOCAL_SCHEMA="""
CREATE TABLE claim_source_binding(k TEXT PRIMARY KEY REFERENCES binding,intent TEXT NOT NULL);
CREATE TABLE claim_source_receipt(k TEXT PRIMARY KEY REFERENCES published,intent TEXT NOT NULL,generation INTEGER NOT NULL,source_digest TEXT NOT NULL);
CREATE TRIGGER csb_update BEFORE UPDATE ON claim_source_binding BEGIN SELECT RAISE(ABORT,'immutable claim source binding'); END;
CREATE TRIGGER csb_delete BEFORE DELETE ON claim_source_binding BEGIN SELECT RAISE(ABORT,'immutable claim source binding'); END;
CREATE TRIGGER csr_update BEFORE UPDATE ON claim_source_receipt BEGIN SELECT RAISE(ABORT,'immutable source receipt'); END;
CREATE TRIGGER csr_delete BEFORE DELETE ON claim_source_receipt BEGIN SELECT RAISE(ABORT,'immutable source receipt'); END;
"""

def intent_digest(original,claim):
    return ce.digest(dict(question=original,claim=claim))

def request_for(original,claim):
    return f"claim{intent_digest(original,claim)} tenant1 supplier task7 1 fake-v1 deterministic-v1 fixture-v1 complete act 1 1 1 1 0 0\n".encode()

def provision(source,local,k,points,original,claim):
    with closing(gen.connect(source)) as db:
        db.execute("PRAGMA journal_mode=WAL")
        db.executescript(SOURCE_SCHEMA)
        db.execute("INSERT INTO source VALUES(1,1,?)",(ce.canonical(points),))
    with closing(gen.connect(local)) as db:
        db.executescript(LOCAL_SCHEMA)
        db.execute("INSERT INTO claim_source_binding VALUES(?,?)",(k,intent_digest(original,claim)))

def update(source,points,timeout=8):
    with closing(split.open_existing(source,timeout)) as db:
        db.execute("UPDATE source SET generation=generation+1,points=? WHERE id=1",(ce.canonical(points),))

def publish(source,local,provider,k,gate,evidence,original,claim,question,crash="",*,timeout=8,locked=None):
    try:
        with closing(split.open_existing(source,timeout)) as s:
            s.execute("BEGIN IMMEDIATE")
            row=s.execute("SELECT generation,points FROM source WHERE id=1").fetchone()
            if row is None:return "hold_source"
            generation,encoded=row
            points=json.loads(encoded)
            if not resolve_again(original,claim,question,points):return "hold_source"
            if locked is not None:locked()
            certificate=(intent_digest(original,claim),generation,ce.digest(points),request_for(original,claim))
            result=split._publish(local,provider,k,1,gate,evidence,crash,timeout,None,certificate)
            s.execute("COMMIT")
            return result
    except (sqlite3.OperationalError, json.JSONDecodeError,TypeError,KeyError,ValueError):
        return "hold_unavailable"
