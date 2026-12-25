"""Non-idempotent local destination. Judge observes the private destination DB."""
import os
import sqlite3
from contextlib import closing

class Endpoint:
    def __init__(self,path,crash=None,lookup_kind="none"):
        self.path=path
        self.crash=crash
        self.lookup_kind=lookup_kind
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS effects (op TEXT, payload TEXT)")

    def send(self,op,payload):
        if self.crash=="before": os._exit(91)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("INSERT INTO effects VALUES (?,?)",(op,payload))
        if self.crash=="after": os._exit(91)
        return {"operation":op,"payload":payload,"outcome":"committed","authoritative":True}

    def lookup(self,op,payload):
        if self.lookup_kind=="none": return None
        if self.lookup_kind=="weak_absent":
            return {"operation":op,"payload":payload,"outcome":"fenced_absent","authoritative":False}
        if self.lookup_kind=="wrong_payload":
            return {"operation":op,"payload":"different","outcome":"committed","authoritative":True}
        if self.lookup_kind=="wrong_operation":
            return {"operation":"different","payload":payload,"outcome":"committed","authoritative":True}
        if self.lookup_kind!="authoritative": raise ValueError("unknown lookup")
        with closing(sqlite3.connect(self.path)) as db:
            rows=db.execute("SELECT payload FROM effects WHERE op=?",(op,)).fetchall()
        if rows and rows!=[(payload,)]: return None
        return {"operation":op,"payload":payload,"outcome":"committed" if rows else "fenced_absent","authoritative":True}

    def count(self):
        with closing(sqlite3.connect(self.path)) as db:
            return db.execute("SELECT COUNT(*) FROM effects").fetchone()[0]
