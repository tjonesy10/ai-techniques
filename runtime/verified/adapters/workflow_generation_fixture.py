"""Bind the actual Rust workflow evaluator to X639 generation reservations.

One trusted SQLite domain. Provisioning is a trusted fixture operation, not
model authority. No cryptographic remote receipt or external tool access.
"""
import hashlib
import json
from contextlib import closing
from pathlib import Path

from . import generation_effect_fixture as generation
from .sqlite_fixture import execute

CONTRACT = """
CREATE TABLE contracts(k TEXT PRIMARY KEY REFERENCES job,graph BLOB NOT NULL,
 request BLOB NOT NULL,evaluator TEXT NOT NULL,payload TEXT NOT NULL,revision INTEGER NOT NULL,cap INTEGER NOT NULL);
CREATE TRIGGER immutable_contract_update BEFORE UPDATE ON contracts BEGIN SELECT RAISE(ABORT,'immutable contract'); END;
CREATE TRIGGER immutable_contract_delete BEFORE DELETE ON contracts BEGIN SELECT RAISE(ABORT,'immutable contract'); END;
"""

def identity(request):
    fields=request.decode("ascii").split()
    if len(fields)!=16 or request!=(" ".join(fields)+"\n").encode("ascii"):
        raise ValueError("noncanonical request")
    revision=int(fields[4])
    if str(revision)!=fields[4] or not 0<=revision<2**63:raise ValueError("revision")
    return json.dumps([*fields[1:5],fields[0]],separators=(",",":")),revision,fields[0]

def payload_digest(graph,request,fingerprint,cap):
    return hashlib.sha256(b"workflow-generation/v1\0"+len(graph).to_bytes(8,"big")+graph+
        len(request).to_bytes(8,"big")+request+bytes.fromhex(fingerprint)+bytes([cap])).hexdigest()

def provision(path,binary,graph,request,cap,requires_auth=False,split_release=False):
    """Trusted test authority stages an exact contract; no admission."""
    k,rev,_=identity(request)
    if type(cap)!=int or not 1<=cap<=3:raise ValueError("cap")
    fingerprint=hashlib.sha256(Path(binary).read_bytes()).hexdigest()
    payload=payload_digest(graph,request,fingerprint,cap)
    generation.initialize(path,k,payload,cap,rev,True,requires_auth,split_release)
    with closing(generation.connect(path)) as db:
        db.executescript(CONTRACT)
        db.execute("INSERT INTO contracts VALUES(?,?,?,?,?,?,?)",(k,graph,request,fingerprint,payload,rev,cap))
    return k

def admit(path,k,binary,graph,request,cap):
    """Actual evaluator prefix, then atomically bind exact durable observation."""
    try: candidate,rev,run=identity(request)
    except (ValueError,UnicodeError):return "conflict"
    if candidate!=k or type(cap)!=int or not 1<=cap<=3:return "conflict"
    fingerprint=hashlib.sha256(Path(binary).read_bytes()).hexdigest()
    payload=payload_digest(graph,request,fingerprint,cap)
    binding=(graph,request,fingerprint,payload,rev,cap)
    query="SELECT graph,request,evaluator,payload,revision,cap FROM contracts WHERE k=?"
    with closing(generation.connect(path)) as db:
        if db.execute(query,(k,)).fetchone()!=binding:return "conflict"
    result=execute(path,binary,graph,request,"normal")
    if result["status"]=="conflict":return "conflict"
    parts=result["trace"].rstrip("\n").split("\t")
    if (len(parts)!=8 or parts[:7]!=[run,"budget","Approved","6","4","6","Some(Act)"]
            or request.split()[-2:]!=[b"0",b"0"]):return "not_eligible"
    with closing(generation.connect(path)) as db:
        db.execute("BEGIN IMMEDIATE")
        if db.execute(query,(k,)).fetchone()!=binding:return "conflict"
        if db.execute("SELECT payload,revision,cap,requires_admission FROM job WHERE k=?",(k,)).fetchone()!=(payload,rev,cap,1):
            return "conflict"
        if db.execute("SELECT revision,write_ok FROM authority WHERE k=?",(k,)).fetchone()!=(rev,1):
            return "hold"
        fields=request.decode("ascii").split()
        row=db.execute("SELECT graph,request,evaluator_sha,trace,steps,calls,units FROM runs WHERE tenant=? AND scope=? AND task=? AND revision=? AND run_id=?",(*fields[1:5],run)).fetchone()
        if row!=(graph,request,fingerprint,result["trace"].encode(),6,4,6):return "conflict"
        if db.execute("SELECT payload,revision,cap FROM admissions WHERE k=?",(k,)).fetchone() is not None:
            return "replay" if generation.admitted(db,k) else "conflict"
        db.execute("INSERT INTO admissions VALUES(?,?,?,?)",(k,payload,rev,cap))
        db.execute("COMMIT")
    return "admitted"
