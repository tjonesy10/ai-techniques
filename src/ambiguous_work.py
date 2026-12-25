"""Persist intent before dispatch; resolve uncertainty only with scoped evidence."""
import sqlite3
from contextlib import closing
from src.event_store import canonical

class Journal:
    def __init__(self,path):
        self.path=path
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS intent (id TEXT PRIMARY KEY, payload TEXT NOT NULL, state TEXT NOT NULL)")

    def begin(self,op,payload):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            row=db.execute("SELECT payload,state FROM intent WHERE id=?",(op,)).fetchone()
            if row:
                if row[0]!=canonical(payload): raise ValueError("intent collision")
                return row[1]
            db.execute("INSERT INTO intent VALUES (?,?,?)",(op,canonical(payload),"pending"))
            return "new"

    def state(self,op):
        with closing(sqlite3.connect(self.path)) as db:
            row=db.execute("SELECT state FROM intent WHERE id=?",(op,)).fetchone()
            return row[0] if row else None

    def mark(self,op,state):
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("UPDATE intent SET state=? WHERE id=?",(state,op))

def receipt_valid(receipt,op,payload):
    return (isinstance(receipt,dict) and receipt.get("operation")==op and
            receipt.get("payload")==payload and receipt.get("authoritative") is True and
            receipt.get("outcome") in ("committed","fenced_absent"))

def work(journal,op,payload,send,lookup,policy):
    if policy not in ("blind","assume","hold","reconcile"):
        raise ValueError("unknown policy")
    prior=journal.begin(op,payload)
    if prior=="complete": return prior
    if prior not in ("new","pending","wait"): raise ValueError("unknown state")
    if prior!="new":
        if policy=="assume":
            journal.mark(op,"complete")
            return "complete"
        if policy=="reconcile":
            receipt=lookup(op,payload)
            if receipt_valid(receipt,op,payload):
                if receipt["outcome"]=="committed":
                    journal.mark(op,"complete")
                    return "complete"
                # Fenced absence means the previous attempt cannot later commit.
            else:
                journal.mark(op,"wait")
                return "wait"
        elif policy=="hold":
            journal.mark(op,"wait")
            return "wait"
    receipt=send(op,payload)
    if receipt_valid(receipt,op,payload) and receipt["outcome"]=="committed":
        journal.mark(op,"complete")
        return "complete"
    journal.mark(op,"wait")
    return "wait"
