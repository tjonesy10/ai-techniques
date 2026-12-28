"""Local-only opaque-provider fixture: at-most-once attempt, not exactly-once effect.

Separate trusted audit channel may confirm an applied effect; it cannot authorize retry.
Do not share these isolated fixture databases with the ordinary effect adapter.
"""
import json
import os

from effect_fixture import LOCAL, connect
from sqlite_fixture import execute

# Opaque provider intentionally has no unique effect key / deduplication.
OPAQUE = """
CREATE TABLE IF NOT EXISTS authority(k TEXT PRIMARY KEY, read_ok INTEGER, write_ok INTEGER, revision TEXT);
CREATE TABLE IF NOT EXISTS observed(seq INTEGER PRIMARY KEY, k TEXT NOT NULL, payload BLOB NOT NULL);
"""
MARKER = """
CREATE TABLE IF NOT EXISTS dispatches(k TEXT PRIMARY KEY REFERENCES intents(k), payload BLOB NOT NULL);
CREATE TRIGGER IF NOT EXISTS dispatch_immutable_update BEFORE UPDATE ON dispatches BEGIN SELECT RAISE(ABORT,'immutable dispatch'); END;
CREATE TRIGGER IF NOT EXISTS dispatch_immutable_delete BEFORE DELETE ON dispatches BEGIN SELECT RAISE(ABORT,'immutable dispatch'); END;
"""

def fields(graph, request):
    q = request.decode("ascii").split()
    key = json.dumps([*q[1:5], q[0]], separators=(",", ":"))
    return key, len(graph).to_bytes(8, "big") + graph + request, q[4]

def reconcile(local, audit, key, payload, seq):
    """Fresh scoped read, exact positive external evidence only; absence cannot release budget."""
    with connect(local, LOCAL + MARKER) as l, connect(audit, OPAQUE) as p:
        l.execute("BEGIN IMMEDIATE")
        marker = l.execute("SELECT payload FROM dispatches WHERE k=?", (key,)).fetchone()
        if marker != (payload,):
            l.execute("ROLLBACK")
            return "invalid_evidence"
        p.execute("BEGIN")  # read-authority snapshot and observed row in one transaction
        read = p.execute("SELECT read_ok FROM authority WHERE k=?", (key,)).fetchone()
        if read != (1,):
            l.execute("ROLLBACK"); p.execute("ROLLBACK")
            return "hold_read"
        record = p.execute("SELECT k,payload FROM observed WHERE seq=?", (seq,)).fetchone()
        if record != (key, payload):
            l.execute("ROLLBACK"); p.execute("ROLLBACK")
            return "invalid_evidence"
        existing = l.execute("SELECT payload FROM settlements WHERE k=?", (key,)).fetchone()
        if existing is None:
            l.execute("INSERT INTO settlements VALUES(?,?)", (key, payload))
        elif existing != (payload,):
            l.execute("ROLLBACK"); p.execute("ROLLBACK")
            return "conflict"
        l.execute("COMMIT"); p.execute("COMMIT")
        return "settled"

def advance(local, provider, binary, graph, request, cap, mode):
    if type(cap) is not int or not 0 <= cap <= 2 or mode not in ("normal","marker","provider","settlement"):
        raise ValueError("fixture configuration")
    admission = execute(local, binary, graph, request, "normal")
    if admission["status"] == "conflict":
        return "conflict"
    if admission["trace"].rstrip("\n").split("\t")[1:7] != ["budget","Approved","6","4","6","Some(Act)"]:
        return "not_eligible"
    k, payload, revision = fields(graph, request)
    with connect(local, LOCAL + MARKER) as l:
        l.execute("BEGIN IMMEDIATE")
        pool = l.execute("SELECT cap FROM effect_pool WHERE id=1").fetchone()
        if pool is None:
            if l.execute("SELECT 1 FROM intents LIMIT 1").fetchone():
                l.execute("ROLLBACK"); return "cap_conflict"
            l.execute("INSERT INTO effect_pool VALUES(1,?)", (cap,))
        elif pool != (cap,):
            l.execute("ROLLBACK"); return "cap_conflict"
        marker = l.execute("SELECT payload FROM dispatches WHERE k=?", (k,)).fetchone()
        if marker is not None:
            settled = l.execute("SELECT payload FROM settlements WHERE k=?", (k,)).fetchone()
            l.execute("COMMIT")
            if marker != (payload,): return "conflict"
            return "settled" if settled == (payload,) else "hold_unknown"
        if l.execute("SELECT 1 FROM intents WHERE k=?", (k,)).fetchone():
            l.execute("ROLLBACK"); return "conflict"
        reserved = l.execute("SELECT coalesce(sum(units),0) FROM intents").fetchone()[0]
        if reserved + 1 > cap:
            l.execute("COMMIT"); return "budget"
        l.execute("INSERT INTO intents VALUES(?,?,1)", (k,payload))
        l.execute("INSERT INTO dispatches VALUES(?,?)", (k,payload))
        l.execute("COMMIT")
    if mode == "marker": os._exit(91)
    # Opaque service does NOT deduplicate. No readback in the regular recovery path.
    with connect(provider, OPAQUE) as p:
        p.execute("BEGIN IMMEDIATE")
        grant = p.execute("SELECT write_ok,revision FROM authority WHERE k=?", (k,)).fetchone()
        if grant != (1,revision):
            p.execute("ROLLBACK"); return "denied"
        seq = p.execute("INSERT INTO observed(k,payload) VALUES(?,?)", (k,payload)).lastrowid
        p.execute("COMMIT")
    if mode == "provider": os._exit(92)
    # For known success, positive exact receipt returned by trusted local service.
    result = reconcile(local, provider, k, payload, seq)
    if mode == "settlement" and result == "settled": os._exit(93)
    return result
