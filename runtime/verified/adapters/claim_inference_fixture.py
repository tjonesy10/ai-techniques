"""Historical raw receipt identity under the local source-generation fence."""
import json, sqlite3
from contextlib import closing
from tools import claim_expression as ce, x648_inference_receipt_binding as history
from tools.x645_claim_intent import resolve_again
from . import claim_source_fixture as source, generation_effect_fixture as gen, split_generation_release_fixture as split

ARTIFACT_SCHEMA="CREATE TABLE raw_artifact(name TEXT PRIMARY KEY,body BLOB NOT NULL)"
LOCAL_SCHEMA="""
CREATE TABLE claim_inference_binding(k TEXT PRIMARY KEY REFERENCES claim_source_binding,receipt_digest TEXT NOT NULL);
CREATE TABLE claim_inference_receipt(k TEXT PRIMARY KEY REFERENCES claim_source_receipt,receipt_digest TEXT NOT NULL);
CREATE TRIGGER cib_update BEFORE UPDATE ON claim_inference_binding BEGIN SELECT RAISE(ABORT,'immutable inference binding'); END;
CREATE TRIGGER cib_delete BEFORE DELETE ON claim_inference_binding BEGIN SELECT RAISE(ABORT,'immutable inference binding'); END;
CREATE TRIGGER cir_update BEFORE UPDATE ON claim_inference_receipt BEGIN SELECT RAISE(ABORT,'immutable inference receipt'); END;
CREATE TRIGGER cir_delete BEFORE DELETE ON claim_inference_receipt BEGIN SELECT RAISE(ABORT,'immutable inference receipt'); END;
"""

def digest(claim,points,files,pins):
    checked=history.bound_compile(claim,points,history.admit(files,points,pins))
    if checked["status"]!="VALID":raise ValueError("invalid claim")
    return ce.digest(checked["inference_receipts"])

def provision(s,l,k,points,original,claim,files,pins,bound=True):
    source.provision(s,l,k,points,original,claim)
    with closing(gen.connect(s)) as db:
        db.execute(ARTIFACT_SCHEMA)
        db.executemany("INSERT INTO raw_artifact VALUES(?,?)",files.items())
    if bound:
        with closing(gen.connect(l)) as db:
            db.executescript(LOCAL_SCHEMA)
            db.execute("INSERT INTO claim_inference_binding VALUES(?,?)",(k,digest(claim,points,files,pins)))

def update(s,files,timeout=8):
    with closing(split.open_existing(s,timeout)) as db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("DELETE FROM raw_artifact")
        db.executemany("INSERT INTO raw_artifact VALUES(?,?)",files.items())
        db.execute("UPDATE source SET generation=generation+1 WHERE id=1")
        db.execute("COMMIT")

def publish(s,l,p,k,gate,evidence,original,claim,question,pins,crash="",*,timeout=8,locked=None):
    try:
        with closing(split.open_existing(s,timeout)) as db:
            db.execute("BEGIN IMMEDIATE")
            generation,encoded=db.execute("SELECT generation,points FROM source WHERE id=1").fetchone()
            points=json.loads(encoded)
            if not resolve_again(original,claim,question,points):return "hold_source"
            try:identity=digest(claim,points,dict(db.execute("SELECT name,body FROM raw_artifact")),pins)
            except (ValueError,KeyError,TypeError,IndexError,ArithmeticError):return "hold_inference"
            if locked is not None:locked()
            certificate=(source.intent_digest(original,claim),generation,ce.digest(points),source.request_for(original,claim),identity)
            result=split._publish(l,p,k,1,gate,evidence,crash,timeout,None,certificate)
            db.execute("COMMIT")
            return result
    except (sqlite3.OperationalError,ValueError,TypeError,KeyError):
        return "hold_unavailable"
