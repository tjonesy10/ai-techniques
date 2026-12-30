"""Explicit, fixture-authorized composite reports over current schema-report receipts."""
import hashlib
import hmac
import json
import os

from runtime import schema_reports as base
from runtime.persistent_worker import canon, hash_of

KEY = b"X520-public-composite-fixture-key"
OPS = {"add", "subtract", "multiply"}
FIELDS = {"task", "rev", "epoch", "schema", "op", "children"}


def sign(contract):
    return hmac.new(KEY, b"X520/contract/v1\0" + canon(contract).encode(), hashlib.sha256).hexdigest()


def setup(c):
    # Do not use executescript here: it would implicitly commit the transaction.
    c.execute("""CREATE TABLE IF NOT EXISTS composite_contracts(
        task TEXT, rev INTEGER, body TEXT, tag TEXT, PRIMARY KEY(task,rev))""")
    c.execute("""CREATE TABLE IF NOT EXISTS composite_reports(
        task TEXT, rev INTEGER, version INTEGER, body TEXT, PRIMARY KEY(task,rev,version))""")
    for table in ("composite_contracts", "composite_reports"):
        for op in ("UPDATE", "DELETE"):
            c.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_{op.lower()}
                BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT,'immutable composite'); END""")


def positive(x):
    return type(x) is int and x > 0


def valid(c, contract, tag, src):
    if (src is None or type(contract) is not dict or set(contract) != FIELDS
            or type(tag) is not str):
        return False
    b = contract
    if (not base.string(b["task"], 128) or not positive(b["rev"]) or not positive(b["epoch"])
            or type(b["op"]) is not str or b["op"] not in OPS or b["schema"] != hash_of(src[1])
            or type(b["children"]) is not list or len(b["children"]) != 2):
        return False
    for child in b["children"]:
        if (type(child) is not dict or set(child) != {"task", "rev", "plan"}
                or not base.string(child["task"], 128) or not positive(child["rev"])
                or not base.plan_ok(src[1], child["plan"])):
            return False
    if len({b["task"], *(x["task"] for x in b["children"])}) != 3:
        return False
    return (hmac.compare_digest(sign(b), tag)
            and c.execute("SELECT epoch,allowed FROM grants WHERE task=?", (b["task"],)).fetchone()
            == (b["epoch"], 1))


def authorize(path, contract, tag):
    with base.transaction(path) as c:
        setup(c)
        if not valid(c, contract, tag, base.snapshot(c)):
            return "held"
        task, rev = contract["task"], contract["rev"]
        prior = c.execute("SELECT rev,body,tag FROM composite_contracts WHERE task=? ORDER BY rev DESC LIMIT 1",
                          (task,)).fetchone()
        if prior and rev <= prior[0]:
            return "replay" if prior == (rev, canon(contract), tag) else "held"
        c.execute("INSERT INTO composite_contracts VALUES(?,?,?,?)", (task, rev, canon(contract), tag))
        return "accepted"


def arithmetic(op, a, b):
    if a is None or b is None:
        return None
    if op == "add":
        return a + b
    if op == "subtract":
        return a - b
    return a * b


def proposal(c, task, children, candidate):
    src = base.snapshot(c)
    raw = c.execute("SELECT body,tag FROM composite_contracts WHERE task=? ORDER BY rev DESC LIMIT 1",
                    (task,)).fetchone()
    if not raw or type(children) is not list or len(children) != 2:
        return None
    contract = json.loads(raw[0])
    if contract.get("task") != task or not valid(c, contract, raw[1], src):
        return None
    checked = []
    for child, offered in zip(contract["children"], children):
        e = base.eligible(c, child["task"])
        if not e or e[0][:3] != src[:3]:
            return None
        b = e[1]
        if b["rev"] != child["rev"] or canon(b["plan"]) != canon(child["plan"]):
            return None
        actual = base.compute(c, *e, child["task"])
        prior = c.execute("SELECT body FROM reports WHERE task=? AND rev=? AND version=?",
                          (child["task"], child["rev"], src[0])).fetchone()
        if type(offered) is not dict or canon(actual) != canon(offered) or prior != (canon(actual),):
            return None
        checked.append(actual)
    expected = arithmetic(contract["op"], checked[0]["value"], checked[1]["value"])
    if type(candidate) is not type(expected) or candidate != expected:
        return None
    report = dict(task=task, rev=contract["rev"], version=src[0], schema=hash_of(src[1]),
                  source=src[2], contract=hash_of(contract), op=contract["op"], children=checked,
                  value=expected)
    return dict(report, receipt=hash_of(report))


def generate(path, task, children, candidate, crash=None):
    with base.transaction(path) as c:
        setup(c)
        report = proposal(c, task, children, candidate)
        if report is None:
            return {"status": "held"}
        key = (task, report["rev"], report["version"])
        prior = c.execute("SELECT body FROM composite_reports WHERE task=? AND rev=? AND version=?", key).fetchone()
        if prior:
            return dict(status="reuse", report=report) if prior == (canon(report),) else {"status": "held"}
        c.execute("INSERT INTO composite_reports VALUES(?,?,?,?)", (*key, canon(report)))
        if crash == "before":
            os._exit(77)
    if crash == "after":
        os._exit(93)
    return dict(status="publish", report=report)


def read(path, task, report):
    if type(report) is not dict or not {"children", "value"} <= set(report):
        return False
    with base.transaction(path) as c:
        setup(c)
        actual = proposal(c, task, report["children"], report["value"])
        if actual is None or canon(actual) != canon(report):
            return False
        return c.execute("SELECT body FROM composite_reports WHERE task=? AND rev=? AND version=?",
                         (task, actual["rev"], actual["version"])).fetchone() == (canon(actual),)
