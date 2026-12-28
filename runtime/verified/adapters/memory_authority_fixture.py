"""Typed local memory admission and report authorization; public fixture key only."""
import hashlib
import hmac
import json
import os

from runtime.verified.adapters import authenticated_receipt_fixture as auth
from runtime.verified.adapters import live_report_fixture as report
from runtime.persistent_worker import canon

KEY = b"public-x441-owner-fixture-not-a-production-key"
SCHEMA = """
CREATE TABLE memory_nodes(id TEXT PRIMARY KEY, body TEXT NOT NULL,
  kind TEXT NOT NULL, taint TEXT NOT NULL, parents TEXT NOT NULL, digest TEXT NOT NULL);
CREATE TABLE memory_outcome(event TEXT PRIMARY KEY, node TEXT NOT NULL REFERENCES memory_nodes(id));
CREATE TABLE memory_epoch(scope INTEGER PRIMARY KEY, revision INTEGER NOT NULL);
CREATE TABLE memory_grants(scope INTEGER, revision INTEGER, node TEXT REFERENCES memory_nodes(id),
  payload TEXT NOT NULL, signature TEXT NOT NULL, PRIMARY KEY(scope,revision,node,payload));
"""

def initialize(c):
    c.executescript(SCHEMA)
    for table in ("memory_nodes", "memory_outcome", "memory_grants"):
        auth.immutable(c, table)
    for s in (1, 2, 3):
        c.execute("INSERT INTO memory_epoch VALUES(?,1)", (s,))

def hash_node(node, body, kind, taint, parents):
    return hashlib.sha256(canon([node, body, kind, taint, parents]).encode()).hexdigest()

def load_node(c, node):
    row = c.execute("SELECT body,kind,taint,parents,digest FROM memory_nodes WHERE id=?", (node,)).fetchone()
    if row is None:
        raise ValueError("missing parent")
    body, kind, taint, parents, digest = row
    if digest != hash_node(node, body, kind, taint, parents):
        raise ValueError("corrupt node")
    return body, kind, json.loads(taint), json.loads(parents), digest

def ingest(c, node, body, route, parents=()):
    # The caller's trusted adapter classifies route; content does not choose it.
    if route == "credential":
        # No body, digest, index or audit payload persisted in this fixture.
        return "discard"
    if route not in ("external", "agent", "owner_fact", "proposal", "summary"):
        raise ValueError("route")
    if type(body) is not str or len(body) > 4096 or type(node) is not str or not node:
        raise ValueError("node")
    if (route == "summary") != bool(parents):
        raise ValueError("parent contract")
    if node in parents or len(set(parents)) != len(parents):
        raise ValueError("parent identity")
    taints = {"external": {"external_untrusted"}, "agent": {"agent_generated"},
              "proposal": {"external_untrusted"}, "owner_fact": set(), "summary": set()}[route]
    for parent in parents:
        taints.update(load_node(c, parent)[2])
    if parents and taints:
        taints.add("derived_from_tainted")
    t, p = canon(sorted(taints)), canon(list(parents))
    row = (node, body, route, t, p, hash_node(node, body, route, t, p))
    prior = c.execute("SELECT * FROM memory_nodes WHERE id=?", (node,)).fetchone()
    if prior is not None:
        if prior != row:
            raise ValueError("node conflict")
        return "replay"
    c.execute("INSERT INTO memory_nodes VALUES(?,?,?,?,?,?)", row)
    return "stored"

def outcome(c, event, node):
    load_node(c, node)
    old = c.execute("SELECT node FROM memory_outcome WHERE event=?", (event,)).fetchone()
    if old:
        if old != (node,):
            raise ValueError("outcome conflict")
        return
    c.execute("INSERT INTO memory_outcome VALUES(?,?)", (event, node))

def factual(c, node):
    body, kind, taint, _, _ = load_node(c, node)
    return body if kind == "owner_fact" and not taint else None

def signature(scope, epoch, node, node_digest, payload):
    return hmac.new(KEY, canon(["x441:release-report:v1",scope,epoch,node,node_digest,payload]).encode(), hashlib.sha256).hexdigest()

def grant(c, scope, epoch, node, payload, sig, crash=False):
    body, kind, taint, _, dig = load_node(c, node)
    current = c.execute("SELECT revision FROM memory_epoch WHERE scope=?", (scope,)).fetchone()
    # Approval can activate only the typed proposed procedure, and binds the
    # actual report digest. It never erases provenance on the source.
    if kind != "proposal" or current != (epoch,) or len(payload) != 64:
        return False
    if not hmac.compare_digest(signature(scope,epoch,node,dig,payload),sig):
        return False
    c.execute("INSERT OR IGNORE INTO memory_grants VALUES(?,?,?,?,?)",(scope,epoch,node,payload,sig))
    if crash:
        os._exit(94)
    return True

def active(c, scope, payload):
    current = c.execute("SELECT revision FROM memory_epoch WHERE scope=?", (scope,)).fetchone()
    if current is None:
        return []
    out = []
    for node,sig in c.execute("SELECT node,signature FROM memory_grants WHERE scope=? AND revision=? AND payload=? ORDER BY node",
                              (scope,current[0],payload)):
        _,kind,_,_,dig = load_node(c,node)
        if kind=="proposal" and hmac.compare_digest(sig,signature(scope,current[0],node,dig,payload)):
            out.append(node)
    return out

def revoke(c, scope):
    c.execute("UPDATE memory_epoch SET revision=revision+1 WHERE scope=?", (scope,))

def release(local,provider,gate,receipt,payload,crash=False):
    def eligible(c,expected,env):
        return bool(active(c,expected[1],expected[3])) and report.reference_check(payload,c,expected,env)
    return auth.publish(local,provider,gate,tuple(receipt[:3]),1,receipt,crash=crash,semantic_check=eligible)
