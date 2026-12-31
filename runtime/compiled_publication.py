"""Local checked proposal publication. Authority and Checked are trusted adapter
inputs, not capabilities available to untrusted model code. No external effect."""
from dataclasses import dataclass
import hashlib
import json
import os
import sqlite3

def canonical(obj):
    return json.dumps(obj,sort_keys=True,separators=(",",":"),allow_nan=False)

def digest(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()

@dataclass(frozen=True)
class Checked:
    payload: str

def connect(path):
    db=sqlite3.connect(path,timeout=5,isolation_level=None)
    db.execute("PRAGMA journal_mode=WAL")
    db.execute("PRAGMA synchronous=FULL")
    return db

def initialize(db,depth):
    db.execute("CREATE TABLE authority(scope TEXT PRIMARY KEY, epoch INTEGER NOT NULL, depth INTEGER NOT NULL, transform INTEGER NOT NULL)")
    db.execute("CREATE TABLE proposals(scope TEXT, request TEXT, receipt TEXT NOT NULL, PRIMARY KEY(scope,request))")
    db.executemany("INSERT INTO authority VALUES(?,?,?,?)",[(s,1,depth,0) for s in ('A','B')])

def current(db,scope):
    return db.execute("SELECT epoch,depth,transform FROM authority WHERE scope=?",(scope,)).fetchone()

def advance(db,scope,transform,expected):
    return db.execute("UPDATE authority SET epoch=epoch+1,transform=? WHERE scope=? AND epoch=?",(transform,scope,expected)).rowcount==1

def publish(db,checked,*,crash=None):
    p=json.loads(checked.payload)
    b=p['binding']
    db.execute("BEGIN IMMEDIATE")
    try:
        if current(db,b['scope'])!=(b['epoch'],b['depth'],b['transform']):
            db.rollback()
            return 'stale',None
        old=db.execute("SELECT receipt FROM proposals WHERE scope=? AND request=?",(b['scope'],p['request'])).fetchone()
        receipt=canonical(dict(proposal=p,identity=digest(p)))
        if old:
            db.rollback()
            return ('replay',json.loads(old[0])) if old[0]==receipt else ('conflict',None)
        db.execute("INSERT INTO proposals VALUES(?,?,?)",(b['scope'],p['request'],receipt))
        if crash=='before': os._exit(71)
        db.commit()
        if crash=='after': os._exit(72)
        return 'first',json.loads(receipt)
    except BaseException:
        db.rollback()
        raise
