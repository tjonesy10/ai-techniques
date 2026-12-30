"""Local finite-bank compatibility receipts, not intent authority or action permission."""
import hashlib
import json
import os
import re
from runtime.clarification_ledger import Ledger


def digest(x):
    return hashlib.sha256(json.dumps(x,ensure_ascii=True,separators=(',',':'),sort_keys=True).encode()).hexdigest()


class ReceiptLedger(Ledger):
    def __init__(self,path,key):
        super().__init__(path,key)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS banks (
            scope TEXT NOT NULL, revision INTEGER NOT NULL, generation INTEGER NOT NULL,
            patterns TEXT NOT NULL, PRIMARY KEY(scope,revision));
        CREATE TABLE IF NOT EXISTS compatibility (
            snapshot TEXT PRIMARY KEY, receipt TEXT NOT NULL);
        """)

    def publish_bank(self,scope,revision,expected,patterns):
        # This pilot accepts only an explicitly restricted grammar and size.
        if (type(expected) is not int or expected<0 or type(revision) is not int or
                not 1<=len(patterns)<=5 or len(set(patterns))!=len(patterns) or
                any(not re.fullmatch(r'(?:[a-z][*+]|\([a-z]\|[a-z]\)[*+]|[a-z]\*[a-z]\*)',p) for p in patterns)):
            return False
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            if self.db.execute("SELECT revision FROM active WHERE scope=?",(scope,)).fetchone()!=(revision,):
                return False
            old=self.db.execute("SELECT generation FROM banks WHERE scope=? AND revision=?",(scope,revision)).fetchone()
            if (old[0] if old else 0)!=expected:
                return False
            self.db.execute("INSERT INTO banks VALUES(?,?,?,?) ON CONFLICT(scope,revision) DO UPDATE SET generation=excluded.generation,patterns=excluded.patterns",
                            (scope,revision,expected+1,json.dumps(patterns)))
            return True

    def _snapshot(self,scope,revision):
        if self.db.execute("SELECT revision FROM active WHERE scope=?",(scope,)).fetchone()!=(revision,):
            return None
        row=self.db.execute("SELECT generation,patterns FROM banks WHERE scope=? AND revision=?",(scope,revision)).fetchone()
        if row is None:
            return None
        gen,raw=row
        patterns=json.loads(raw); evidence=self.history(scope,revision)
        identity=dict(scope=scope,revision=revision,generation=gen,bank=digest(patterns),evidence=digest(evidence))
        return identity,patterns,evidence

    def snapshot(self,scope,revision):
        with self.db:
            self.db.execute("BEGIN")
            return self._snapshot(scope,revision)

    @staticmethod
    def verify(snapshot,receipt):
        if snapshot is None:
            return False
        identity,patterns,evidence=snapshot
        survivors=[p for p in patterns if all(bool(re.fullmatch(p,w))==label for w,label in evidence)]
        return receipt==dict(identity,survivors=survivors)

    def submit(self,scope,revision,receipt,crash=None):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            snap=self._snapshot(scope,revision)
            if not self.verify(snap,receipt):
                return "held"
            key=digest(snap[0]); body=json.dumps(receipt,sort_keys=True,separators=(',',':'))
            old=self.db.execute("SELECT receipt FROM compatibility WHERE snapshot=?",(key,)).fetchone()
            if old is not None:
                return "replay" if old==(body,) else "held"
            self.db.execute("INSERT INTO compatibility VALUES(?,?)",(key,body))
            if crash=="before":
                os._exit(77)
        if crash=="after":
            os._exit(93)
        return "stored"

    def current_receipt(self,scope,revision):
        with self.db:
            self.db.execute("BEGIN")
            snap=self._snapshot(scope,revision)
            if snap is None:
                return None
            row=self.db.execute("SELECT receipt FROM compatibility WHERE snapshot=?",(digest(snap[0]),)).fetchone()
            if row is None:
                return None
            receipt=json.loads(row[0])
            return receipt if self.verify(snap,receipt) else None
