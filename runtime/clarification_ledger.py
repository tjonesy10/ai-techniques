"""Revision-bound local label evidence; consistency is not intent authority."""
import hashlib
import hmac
import json
import os
import sqlite3


def sign(key, scope, revision, word, label):
    body=json.dumps([scope,revision,word,label],ensure_ascii=True,separators=(',',':'))
    return hmac.new(key,body.encode(),hashlib.sha256).hexdigest()


class Ledger:
    def __init__(self,path,key):
        self.key=key
        self.db=sqlite3.connect(path,timeout=5)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS active (
            scope TEXT PRIMARY KEY, revision INTEGER NOT NULL CHECK(revision>0));
        CREATE TABLE IF NOT EXISTS evidence (
            seq INTEGER PRIMARY KEY, scope TEXT NOT NULL, revision INTEGER NOT NULL,
            word TEXT NOT NULL, label INTEGER NOT NULL CHECK(label IN (0,1)), mac TEXT NOT NULL,
            UNIQUE(scope,revision,word));
        """)
    def close(self):
        self.db.close()

    def advance(self,scope,expected,new):
        if type(expected) is not int or type(new) is not int or new!=expected+1 or expected<0:
            return False
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            row=self.db.execute("SELECT revision FROM active WHERE scope=?",(scope,)).fetchone()
            if (row[0] if row else 0)!=expected:
                return False
            self.db.execute("INSERT INTO active VALUES (?,?) ON CONFLICT(scope) DO UPDATE SET revision=excluded.revision",(scope,new))
            return True

    def history(self,scope,revision):
        rows=self.db.execute("SELECT word,label,mac FROM evidence WHERE scope=? AND revision=? ORDER BY seq",(scope,revision)).fetchall()
        if any(not hmac.compare_digest(mac,sign(self.key,scope,revision,w,bool(b))) for w,b,mac in rows):
            raise ValueError("bad stored evidence")
        return [(w,bool(b)) for w,b,_ in rows]

    def current(self,scope,expected):
        # Bind pointer and evidence in the same read snapshot.
        with self.db:
            self.db.execute("BEGIN")
            row=self.db.execute("SELECT revision FROM active WHERE scope=?",(scope,)).fetchone()
            if row!=(expected,):
                return None
            return self.history(scope,expected)

    def record(self,scope,revision,word,label,mac,crash=None):
        if (type(revision) is not int or revision<1 or type(label) is not bool or
                type(scope) is not str or not scope or type(word) is not str or
                any(not 32<=ord(c)<=126 for c in word) or type(mac) is not str):
            return "held"
        if not hmac.compare_digest(mac,sign(self.key,scope,revision,word,label)):
            return "held"
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.db.execute("SELECT revision FROM active WHERE scope=?",(scope,)).fetchone()!=(revision,):
                return "held"
            old=self.db.execute("SELECT label,mac FROM evidence WHERE scope=? AND revision=? AND word=?",(scope,revision,word)).fetchone()
            if old is not None:
                return "replay" if old==(int(label),mac) else "held"
            self.db.execute("INSERT INTO evidence(scope,revision,word,label,mac) VALUES (?,?,?,?,?)",(scope,revision,word,int(label),mac))
            if crash=="before":
                os._exit(77)
        if crash=="after":
            os._exit(93)
        return "stored"
