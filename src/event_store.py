"""Disk-backed synthetic evidence log; not a general-purpose security boundary."""
import json
import math
import sqlite3
from contextlib import closing
from pathlib import Path
from src.memory import answer
from src.retraction import coarse

def canonical(event):
    return json.dumps(event,sort_keys=True,separators=(",",":"),allow_nan=False,ensure_ascii=True)

def validate(event):
    common={"id","key","op","observed_at","effective_at"}
    if not isinstance(event,dict) or not common<=set(event):
        raise ValueError("missing event fields")
    op=event["op"]
    if op not in ("set","retract","withhold"):
        raise ValueError("unknown operation")
    extra={"set":{"value"},"retract":{"target"},"withhold":set()}[op]
    if set(event)!=common|extra:
        raise ValueError("unexpected or missing operation fields")
    for k in ("id","key"):
        if not isinstance(event[k],str) or not event[k]:
            raise ValueError("nonempty ID and key required")
    for k in ("observed_at","effective_at"):
        if type(event[k]) is not int or not -(2**63)<=event[k]<2**63:
            raise ValueError("timestamp must be a signed 64-bit integer")
    if op=="retract" and (not isinstance(event["target"],str) or not event["target"]):
        raise ValueError("target must be a nonempty ID")
    if op=="set":
        value=event["value"]
        if type(value) not in (str,int,float,bool,type(None)) or (type(value) is float and not math.isfinite(value)):
            raise ValueError("finite scalar value required")
    return canonical(event)

class EventStore:
    def __init__(self,path):
        self.path=Path(path)
        with closing(self._connect()) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS events(id TEXT PRIMARY KEY, key TEXT NOT NULL, observed INTEGER NOT NULL, payload TEXT NOT NULL)")
            db.execute("CREATE INDEX IF NOT EXISTS events_key_observed ON events(key,observed)")
    def _connect(self):
        db=sqlite3.connect(self.path,timeout=5)
        db.execute("PRAGMA synchronous=FULL")
        return db
    def append(self,events):
        # Validate the entire input before opening the write transaction.
        prepared=[]
        for e in events:
            payload=validate(e)
            prepared.append((e["id"],e["key"],e["observed_at"],payload))
        inserted=0
        with closing(self._connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            for id,key,observed,payload in prepared:
                prior=db.execute("SELECT payload FROM events WHERE id=?",(id,)).fetchone()
                if prior:
                    if prior[0]!=payload:
                        raise ValueError("immutable event ID collision")
                    continue
                db.execute("INSERT INTO events VALUES (?,?,?,?)",(id,key,observed,payload))
                inserted+=1
        return inserted
    def query(self,q):
        if q["key"] not in q["allowed_keys"]:
            return answer("denied")
        if q["kind"] not in ("snapshot","prior"):
            raise ValueError("unknown query kind")
        with closing(self._connect()) as db:
            visible=[json.loads(r[0]) for r in db.execute("SELECT payload FROM events WHERE key=? AND observed<=?",(q["key"],q["known_through"]))]
        return coarse(visible,q)
    def audit_export(self):
        """Privileged synthetic audit export. Never give to an untrusted query caller."""
        with closing(self._connect()) as db:
            return [json.loads(r[0]) for r in db.execute("SELECT payload FROM events ORDER BY id")]
