"""Local version-bound registry for proposed text skills, not semantic authorization."""
import hashlib
import json
import sqlite3
from pathlib import Path


def canonical(obj):
    return json.dumps(obj,sort_keys=True,ensure_ascii=False,separators=(",",":"))


def digest(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


class Registry:
    def __init__(self,path):
        self.db=sqlite3.connect(path)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=FULL")
        self.db.execute("""CREATE TABLE IF NOT EXISTS versions (
            skill TEXT NOT NULL, revision INTEGER NOT NULL, evidence TEXT NOT NULL,
            program TEXT NOT NULL, bank TEXT NOT NULL, token TEXT NOT NULL,
            PRIMARY KEY(skill,revision))""")
        self.db.commit()

    def close(self):
        self.db.close()

    def latest(self,skill):
        row=self.db.execute("SELECT revision,evidence,program,bank,token FROM versions WHERE skill=? ORDER BY revision DESC LIMIT 1",(skill,)).fetchone()
        return row

    def promote(self,skill,evidence,program,bank,expected):
        # Every new observation advances the version, even if program is unchanged.
        # Atomic CAS; no external execution is performed.
        self.db.execute("BEGIN IMMEDIATE")
        try:
            previous=self.latest(skill)
            if (previous[0] if previous else 0)!=expected:
                self.db.rollback()
                return None
            rev=expected+1
            pd=canonical(program)
            token=digest([skill,rev,evidence,pd,bank])
            self.db.execute("INSERT INTO versions VALUES (?,?,?,?,?,?)",(skill,rev,evidence,pd,bank,token))
            self.db.commit()
            return token
        except BaseException:
            self.db.rollback()
            raise

    def current(self,skill,token):
        row=self.latest(skill)
        if row is None or token!=row[-1]:
            return False
        revision,evidence,program,bank,saved=row
        return saved==digest([skill,revision,evidence,program,bank])
