"""Local research dossier gate: untrusted logical proposals, trusted issued jobs."""
import json
import os
import sqlite3
from contextlib import closing

from src.checked_normalization import normalize, verify_normalization
from src.source_certificates import ground, produce
from src.certificate_check import check
from src.external_logic import classification
from src.workflow_dag import canonical, digest

MODES = ("certificate_only", "source_checked", "issued_checked")
PIPELINE = 1


def db(path):
    conn = sqlite3.connect(path, isolation_level=None)
    conn.execute("PRAGMA synchronous=FULL")
    return conn


def initialize(path, source):
    with closing(db(path)) as c:
        c.executescript("""
        CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1), source TEXT NOT NULL,
          revision INTEGER NOT NULL, epoch INTEGER NOT NULL, active INTEGER NOT NULL,
          pipeline INTEGER NOT NULL, note TEXT NOT NULL);
        CREATE TABLE jobs(id TEXT PRIMARY KEY, snapshot TEXT NOT NULL);
        CREATE TABLE releases(op TEXT PRIMARY KEY, job TEXT NOT NULL, packet_sha TEXT NOT NULL,
          snapshot TEXT NOT NULL, label TEXT NOT NULL);
        """)
        c.execute("INSERT INTO state VALUES(1,?,0,0,1,?, '')", (source, PIPELINE))


def snapshot(c):
    source, rev, epoch, active, pipeline = c.execute(
        "SELECT source,revision,epoch,active,pipeline FROM state").fetchone()
    return [source, rev, epoch, active, pipeline]


def revise(path, source=None, active=None, pipeline=False, note=None):
    with closing(db(path)) as c:
        c.execute("BEGIN IMMEDIATE")
        if source is not None:
            c.execute("UPDATE state SET source=?,revision=revision+1", (source,))
        if active is not None:
            c.execute("UPDATE state SET active=?,epoch=epoch+1", (int(active),))
        if pipeline:
            c.execute("UPDATE state SET pipeline=pipeline+1")
        if note is not None:
            c.execute("UPDATE state SET note=?", (note,))
        c.commit()


def issue(path, job):
    """Trusted coordinator assigns a job; worker cannot modify its snapshot."""
    with closing(db(path)) as c:
        c.execute("BEGIN IMMEDIATE")
        s = snapshot(c)
        if not s[3] or s[4] != PIPELINE:
            raise ValueError("inactive or incompatible pipeline")
        old = c.execute("SELECT snapshot FROM jobs WHERE id=?", (job,)).fetchone()
        value = canonical(s)
        if old and old[0] != value:
            raise ValueError("job reuse")
        if not old:
            c.execute("INSERT INTO jobs VALUES(?,?)", (job, value))
        c.commit()
        return s[0]


def propose(source):
    """Deterministic stand-in for a worker; proposals are never authority."""
    target, receipt = normalize(source)
    problem = ground(target)
    pair = {s: produce(problem, s)[0] for s in ("not_query", "query")}
    label = classification(tuple(pair[s]["kind"] == "sat" for s in ("not_query", "query")))
    return {"target":target, "normalization":receipt, "proofs":pair, "label":label}


def verify_packet(packet, source=None):
    if type(packet) is not dict or set(packet) != {"target","normalization","proofs","label"}:
        return False
    try:
        target = packet["target"]
        if not isinstance(target, str) or len(target) > 40000:
            return False
        if source is not None and not verify_normalization(source,target,packet["normalization"]):
            return False
        if type(packet["proofs"]) is not dict or set(packet["proofs"]) != {"not_query","query"}:
            return False
        problem = ground(target)
        pair = tuple(check(problem,s,packet["proofs"][s])["sat"] for s in ("not_query","query"))
        return packet["label"] == classification(pair)
    except (ValueError, KeyError, TypeError, IndexError, AttributeError, RecursionError, AssertionError):
        return False


def release(path, mode, job, op, packet, crash=None):
    """No worker-controlled job or epoch in packet; compare and commit atomically.

    Local trusted DB only; operation identity is issued by coordinator. Historical
    replay returns a receipt, never re-publishes an obsolete conclusion.
    """
    if mode not in MODES:
        raise ValueError("mode")
    try:
        packet_sha = digest(packet)
    except (TypeError, ValueError, RecursionError):
        return "blocked"
    with closing(db(path)) as c:
        c.execute("BEGIN IMMEDIATE")
        old = c.execute("SELECT job,packet_sha FROM releases WHERE op=?", (op,)).fetchone()
        if old:
            return "replay" if old == (job,packet_sha) else "collision"
        row = c.execute("SELECT snapshot FROM jobs WHERE id=?", (job,)).fetchone()
        current = snapshot(c)
        if not row:
            return "blocked"
        issued = json.loads(row[0])
        if mode == "issued_checked" and (issued != current or not current[3] or current[4] != PIPELINE):
            return "blocked"
        if not verify_packet(packet, None if mode=="certificate_only" else current[0]):
            return "blocked"
        c.execute("INSERT INTO releases VALUES(?,?,?,?,?)",
                  (op,job,packet_sha,canonical(current),packet["label"]))
        if crash == "before":
            os._exit(41)
        c.commit()
        if crash == "after":
            os._exit(42)
        return "released"


def visible(path):
    """Only currently valid releases are exposed as active results."""
    with closing(db(path)) as c:
        c.execute("BEGIN")
        current = snapshot(c)
        if not current[3] or current[4] != PIPELINE:
            return []
        return c.execute("SELECT op,label FROM releases WHERE snapshot=? ORDER BY op",
                         (canonical(current),)).fetchall()
