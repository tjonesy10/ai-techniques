"""Dimensioned, revision-pinned calculation publication in a trusted SQLite fixture.
The caller authenticates contracts; a numerical candidate never supplies authority.
"""
import hashlib
import hmac
import json
import os
from fractions import Fraction

from runtime import calculation_dag as grammar, schema_reports as base
from runtime.persistent_worker import canon, hash_of

KEY = b"X523-public-test-contract-key"
DIMENSIONS = ("USD", "EUR", "kg", "item")
ZERO = [0] * len(DIMENSIONS)
FIELDS = {"task", "rev", "epoch", "version", "source", "program", "unit"}


def sign(contract):
    return hmac.new(KEY, b"X523/contract/v1\0" + canon(contract).encode(), hashlib.sha256).hexdigest()


def quantity(number, unit):
    return [number.numerator, number.denominator, list(unit)]


def decoded(row):
    if (type(row) is not list or len(row) != 3 or
            type(row[0]) is not int or type(row[1]) is not int or row[1] <= 0 or
            max(abs(row[0]).bit_length(), row[1].bit_length()) > 120 or
            not unit_ok(row[2])):
        raise grammar.Hold("quantity")
    f = Fraction(row[0], row[1])
    if row != quantity(f, row[2]):
        raise grammar.Hold("canonical")
    return f, row[2]


def unit_ok(u):
    return type(u) is list and len(u) == len(DIMENSIONS) and all(type(x) is int and abs(x) <= 4 for x in u)


def cells_ok(cells):
    if type(cells) is not dict or not 1 <= len(cells) <= 1000:
        return False
    try:
        return all(base.string(k, 128) and decoded(v) for k, v in cells.items())
    except (TypeError, ValueError):
        return False


def evaluate(program, cells):
    if type(program) is not list or not 1 <= len(program) <= grammar.MAX_STEPS:
        raise grammar.Hold("steps")
    # A direct observation is a distinct unary, source-backed contract.
    # Do not introduce an artificial multiplying-by-one operation or permit
    # observations inside a calculation graph; existing binary DAGs are unchanged.
    if len(program) == 1 and type(program[0]) is list and program[0][:1] == ["observe"]:
        step = program[0]
        if (len(step) != 2 or type(step[1]) is not list or len(step[1]) != 2
                or step[1][0] != "cell" or type(step[1][1]) is not str
                or step[1][1] not in cells):
            raise grammar.Hold("observation")
        value, unit = decoded(cells[step[1][1]])
        return [quantity(value, unit)]
    values, dependencies, used = [], [], []
    for i, step in enumerate(program):
        if type(step) is not list or len(step) != 3 or step[0] not in grammar.OPS:
            raise grammar.Hold("operation")
        def resolve(arg):
            if type(arg) is not list or len(arg) != 2:
                raise grammar.Hold("operand")
            tag, key = arg
            if tag == "cell" and type(key) is str and key in cells:
                return decoded(cells[key]), set(), {key}
            if tag == "const" and type(key) is int and key in grammar.CONSTANTS:
                return (Fraction(key), ZERO), set(), set()
            if tag == "ref" and type(key) is int and 0 <= key < i:
                return decoded(values[key]), dependencies[key] | {key}, used[key]
            raise grammar.Hold("binding")
        (a, u), da, ca = resolve(step[1])
        (b, v), db, cb = resolve(step[2])
        op = step[0]
        if op in ("add", "subtract"):
            if u != v:
                raise grammar.Hold("dimension")
            val = quantity(a+b if op == "add" else a-b, u)
        elif op == "multiply":
            val = quantity(a*b, [x+y for x,y in zip(u,v)])
        else:
            if not b:
                raise grammar.Hold("zero")
            val = quantity(a/b, [x-y for x,y in zip(u,v)])
        decoded(val)
        values.append(val)
        dependencies.append(da | db)
        used.append(ca | cb)
    if dependencies[-1] != set(range(len(program)-1)) or not used[-1]:
        raise grammar.Hold("unbound")
    return values


def setup(c):
    for table, schema in (
        ("dag_sources", "version INTEGER PRIMARY KEY, body TEXT, digest TEXT"),
        ("dag_contracts", "task TEXT, rev INTEGER, body TEXT, tag TEXT, PRIMARY KEY(task,rev)"),
        ("dag_reports", "task TEXT, rev INTEGER, version INTEGER, body TEXT, PRIMARY KEY(task,rev,version)"),
    ):
        c.execute(f"CREATE TABLE IF NOT EXISTS {table}({schema})")
        for op in ("UPDATE", "DELETE"):
            c.execute(f"""CREATE TRIGGER IF NOT EXISTS {table}_no_{op.lower()}
                BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT,'immutable DAG'); END""")


def install(path, version, cells):
    if type(version) is not int or not cells_ok(cells):
        raise ValueError("source")
    with base.transaction(path) as c:
        setup(c)
        prev = c.execute("SELECT MAX(version) FROM dag_sources").fetchone()[0] or 0
        if version != prev+1:
            raise ValueError("source version")
        digest = hash_of([version, cells])
        c.execute("INSERT INTO dag_sources VALUES(?,?,?)", (version, canon(cells), digest))
    return digest


def snapshot(c):
    r = c.execute("SELECT version,body,digest FROM dag_sources ORDER BY version DESC LIMIT 1").fetchone()
    if r is None:
        return None
    try:
        cells = json.loads(r[1])
        if cells_ok(cells) and hash_of([r[0], cells]) == r[2]:
            return r[0], cells, r[2]
    except (ValueError, TypeError):
        pass
    return None


def checked(c, contract, tag, src):
    b = contract
    if (src is None or type(b) is not dict or set(b) != FIELDS or type(tag) is not str
            or not base.string(b["task"], 128)
            or any(type(b[k]) is not int or b[k]<1 for k in ("rev","epoch","version"))
            or b["version"] != src[0] or b["source"] != src[2] or not unit_ok(b["unit"])):
        return None
    try:
        if not hmac.compare_digest(sign(b),tag):
            return None
        if c.execute("SELECT epoch,allowed FROM grants WHERE task=?", (b["task"],)).fetchone() != (b["epoch"],1):
            return None
        vals = evaluate(b["program"],src[1])
        if vals[-1][2] != b["unit"]:
            return None
        return vals
    except (ValueError, TypeError, KeyError, OverflowError):
        return None


def authorize(path, contract, tag):
    with base.transaction(path) as c:
        setup(c)
        if checked(c,contract,tag,snapshot(c)) is None:
            return "held"
        key = contract["task"], contract["rev"]
        prev = c.execute("SELECT rev,body,tag FROM dag_contracts WHERE task=? ORDER BY rev DESC LIMIT 1",(key[0],)).fetchone()
        if prev and key[1] <= prev[0]:
            return "reuse" if prev == (key[1],canon(contract),tag) else "held"
        c.execute("INSERT INTO dag_contracts VALUES(?,?,?,?)",(*key,canon(contract),tag))
        return "accepted"


def make_receipt(contract, values):
    body = dict(task=contract["task"], rev=contract["rev"], version=contract["version"],
                source=contract["source"], contract=hash_of(contract),
                program=contract["program"], values=values)
    return dict(body,digest=hash_of(body))


def current(c, task, candidate, *, snapshot_fn=snapshot):
    if not base.string(task,128) or type(candidate) is not dict:
        return None
    row = c.execute("SELECT rev,body,tag FROM dag_contracts WHERE task=? ORDER BY rev DESC LIMIT 1",(task,)).fetchone()
    if not row:
        return None
    try:
        b=json.loads(row[1])
        if b["task"]!=task or b["rev"]!=row[0]:
            return None
        v=checked(c,b,row[2],snapshot_fn(c))
        if v is not None:
            expected=make_receipt(b,v)
            if canon(candidate)==canon(expected):
                return expected
    except (TypeError, ValueError, KeyError):
        pass
    return None


def publish(path, task, candidate, crash=None):
    with base.transaction(path) as c:
        setup(c)
        r=current(c,task,candidate)
        if r is None:
            return "held"
        key=task,r["rev"],r["version"]
        prev=c.execute("SELECT body FROM dag_reports WHERE task=? AND rev=? AND version=?",key).fetchone()
        if prev:
            return "reuse" if prev==(canon(r),) else "held"
        c.execute("INSERT INTO dag_reports VALUES(?,?,?,?)",(*key,canon(r)))
        if crash=="before":
            os._exit(77)
    if crash=="after":
        os._exit(93)
    return "publish"


def read(path, task, candidate):
    with base.transaction(path) as c:
        setup(c)
        r=current(c,task,candidate)
        return r is not None and c.execute("SELECT body FROM dag_reports WHERE task=? AND rev=? AND version=?",
            (task,r["rev"],r["version"])).fetchone()==(canon(r),)
