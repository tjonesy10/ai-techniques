"""SQLite whole-snapshot correctness reference; not a production datastore."""
import gzip
import json
import os
import sqlite3
from collections import Counter
import numpy as np
from src.reversible_nb import ReversibleNB
from src.sparse_nb import SparseNB, DIM

def restore(blob):
    record=json.loads(gzip.decompress(blob))
    obj=ReversibleNB.__new__(ReversibleNB)
    obj.model=SparseNB.from_checkpoint(gzip.compress(json.dumps(record["model"]).encode()))
    obj.scope=record["scope"];obj.observations=record["observations"];obj.receipts=record["receipts"]
    if not isinstance(obj.scope,str) or not obj.scope:raise ValueError("invalid scope")
    counts={label:Counter() for label in obj.model.labels};docs=Counter()
    for target, (label,version,indices,values) in obj.observations.items():
        if not target or type(version) is not int or version<0 or len(indices)!=len(values):
            raise ValueError("invalid observation")
        if (len(set(indices))!=len(indices) or any(type(i) is not int or not 0<=i<DIM for i in indices)
                or any(type(v) is not int or v<=0 for v in values)):
            raise ValueError("invalid feature contribution")
        if label is not None:
            if label not in counts:raise ValueError("unknown label")
            docs[label]+=1;counts[label].update(dict(zip(indices,values)))
    for i,label in enumerate(obj.model.labels):
        row=obj.model.counts.getrow(i)
        if counts[label]!=Counter(dict(zip(row.indices.tolist(),row.data.tolist()))) or docs[label]!=int(obj.model.docs[i]):
            raise ValueError("statistics/provenance disagreement")
    revisions=set()
    for op,(scope,target,revision,label) in obj.receipts.items():
        if (not op or scope!=obj.scope or target not in obj.observations or type(revision) is not int
                or not 0<=revision<obj.observations[target][1] or
                (label is not None and label not in counts) or (target,revision) in revisions):
            raise ValueError("invalid receipt")
        revisions.add((target,revision))
    return obj

def connect(path):
    db=sqlite3.connect(path,timeout=10,isolation_level=None)
    db.execute("PRAGMA synchronous=FULL")
    return db

def initialize(path,model):
    db=connect(path)
    try:
        db.execute("CREATE TABLE snapshot (id INTEGER PRIMARY KEY CHECK(id=1), blob BLOB NOT NULL)")
        db.execute("INSERT INTO snapshot VALUES (1,?)",(model.checkpoint(),))
    finally:db.close()

def read(path):
    db=connect(path)
    try:return restore(db.execute("SELECT blob FROM snapshot WHERE id=1").fetchone()[0])
    finally:db.close()

def apply(path,request,method="atomic",crash=None):
    if method not in ("atomic","split"):raise ValueError("unknown mode")
    db=connect(path)
    try:
        db.execute("BEGIN IMMEDIATE")
        model=restore(db.execute("SELECT blob FROM snapshot WHERE id=1").fetchone()[0])
        status=model.apply(*request)
        if status=="retry":
            db.rollback();return status
        if crash=="before_write":os._exit(73)
        final=model.checkpoint()
        if method=="split":
            del model.receipts[request[0]]
            db.execute("UPDATE snapshot SET blob=? WHERE id=1",(model.checkpoint(),))
            db.commit()
            if crash=="after_write":os._exit(73)
            db.execute("BEGIN IMMEDIATE")
        db.execute("UPDATE snapshot SET blob=? WHERE id=1",(final,))
        if method=="atomic" and crash=="after_write":os._exit(73)
        db.commit()
        if crash=="after_commit":os._exit(73)
        return status
    finally:db.close()
