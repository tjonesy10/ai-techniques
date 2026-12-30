"""Source-qualified arithmetic on X523's existing transactional DAG worker.

The trusted source importer and independent contract issuer are separate from
the candidate. A coordinate/hash establishes identity, not semantic intent.
"""
import json
import os
import re

from runtime import durable_dag as d, calculation_dag as g, schema_reports as base
from runtime.persistent_worker import canon, hash_of

FIELDS = ("table", "pre_text", "post_text")
# Match complete numeric spans, not arbitrary substrings of a larger numeral.
TEXT_NUM = re.compile(
    r"(?<![\w.,+\-])(?:\(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,8})?\)|"
    r"-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,8})?)(?!\w|[.,]\d)"
)


def source_fields(row):
    return {f: row[f] for f in FIELDS}


def source_ok(doc):
    return (type(doc) is dict and set(doc) == set(FIELDS)
            and all(type(doc[f]) is list for f in FIELDS)
            and all(type(row) is list and all(type(x) is str for x in row) for row in doc["table"])
            and all(type(x) is str for f in FIELDS[1:] for x in doc[f])
            and len(canon(doc)) <= 1_000_000)


def raw_at(doc, address):
    if (type(address) is not list or len(address) != 4 or address[0] not in FIELDS
            or any(type(i) is not int or i < 0 for i in address[1:])):
        raise g.Hold("address")
    f, i, j, k = address
    if i >= len(doc[f]):
        raise g.Hold("parent")
    if f == "table":
        if i == 0 or j == 0 or k != 0 or j >= len(doc[f][i]):
            raise g.Hold("cell")
        return doc[f][i][j]
    line = doc[f][i]
    if k <= j or k > len(line) or not any(m.span() == (j,k) for m in TEXT_NUM.finditer(line)):
        raise g.Hold("span")
    return line[j:k]


def materialize(version, doc, addresses):
    if type(version) is not int or version < 1 or not source_ok(doc) or type(addresses) is not list:
        raise g.Hold("source")
    identity = hash_of(doc)
    bindings, cells = {}, {}
    for address in addresses:
        raw = raw_at(doc,address)
        v,_ = g.surface(raw)
        if abs(v)>10**9:
            raise g.Hold("bound")
        binding = dict(document=identity, version=version, address=address, raw=hash_of(raw))
        ident = hash_of(binding)
        if ident in bindings:
            raise g.Hold("duplicate")
        bindings[ident] = binding
        cells[ident] = d.quantity(v,d.ZERO)
    if not d.cells_ok(cells):
        raise g.Hold("cells")
    return bindings,cells


def setup(c):
    d.setup(c)
    c.execute("CREATE TABLE IF NOT EXISTS dag_documents(version INTEGER PRIMARY KEY, body TEXT NOT NULL, bindings TEXT NOT NULL)")
    for op in ("UPDATE","DELETE"):
        c.execute(f"""CREATE TRIGGER IF NOT EXISTS dag_documents_no_{op.lower()}
                  BEFORE {op} ON dag_documents BEGIN SELECT RAISE(ABORT,'immutable document'); END""")


def install(path,version,doc,addresses):
    bindings,cells = materialize(version,doc,addresses)
    digest = hash_of([version,cells])
    with base.transaction(path) as c:
        setup(c)
        prev = c.execute("SELECT MAX(version) FROM dag_sources").fetchone()[0] or 0
        if version != prev+1:
            raise g.Hold("version")
        c.execute("INSERT INTO dag_documents VALUES(?,?,?)",(version,canon(doc),canon(bindings)))
        c.execute("INSERT INTO dag_sources VALUES(?,?,?)",(version,canon(cells),digest))
    return digest,bindings,cells


def snapshot(c):
    src = d.snapshot(c)
    if src is None:
        return None
    try:
        row=c.execute("SELECT version,body,bindings FROM dag_documents ORDER BY version DESC LIMIT 1").fetchone()
        if row is None or row[0]!=src[0]:
            return None
        doc,bindings=json.loads(row[1]),json.loads(row[2])
        if type(bindings) is not dict:
            return None
        fresh,cells=materialize(src[0],doc,[b["address"] for b in bindings.values()])
        if canon(fresh)==canon(bindings) and canon(cells)==canon(src[1]):
            return src
    except (ValueError,TypeError,KeyError,OverflowError,AttributeError):
        pass
    return None


def _authorize(path,contract,tag, *, snapshot_fn=snapshot):
    with base.transaction(path) as c:
        setup(c)
        if d.checked(c,contract,tag,snapshot_fn(c)) is None:
            return "held"
        key=contract["task"],contract["rev"]
        prev=c.execute("SELECT rev,body,tag FROM dag_contracts WHERE task=? ORDER BY rev DESC LIMIT 1",(key[0],)).fetchone()
        if prev and key[1]<=prev[0]:
            return "reuse" if prev==(key[1],canon(contract),tag) else "held"
        c.execute("INSERT INTO dag_contracts VALUES(?,?,?,?)",(*key,canon(contract),tag))
        return "accepted"


def _current(c,task,candidate,snapshot_fn,reuse):
    src=snapshot_fn(c)
    if src is None:
        return None
    return d.current(c,task,candidate,snapshot_fn=(lambda _: src) if reuse else d.snapshot)


def _publish(path,task,candidate,crash=None, *, snapshot_fn=snapshot,reuse=False):
    with base.transaction(path) as c:
        setup(c)
        r=_current(c,task,candidate,snapshot_fn,reuse)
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


def _read(path,task,candidate, *, snapshot_fn=snapshot,reuse=False):
    with base.transaction(path) as c:
        setup(c)
        r=_current(c,task,candidate,snapshot_fn,reuse)
        return r is not None and c.execute("SELECT body FROM dag_reports WHERE task=? AND rev=? AND version=?",
            (task,r["rev"],r["version"])).fetchone()==(canon(r),)


class ValidatedSnapshot:
    """One-entry process-local memo of fully verified immutable row bytes.

    Re-read both current rows inside every existing SQL transaction. No trust
    in a version alone, a stored hash alone, or a cross-transaction grant.
    Only the private verifier owns the cached decoded cells.
    """
    def __init__(self):
        self._rows = self._src = None
        self.hits = self.misses = 0

    def __call__(self,c):
        rows = (
            c.execute("SELECT version,body,digest FROM dag_sources ORDER BY version DESC LIMIT 1").fetchone(),
            c.execute("SELECT version,body,bindings FROM dag_documents ORDER BY version DESC LIMIT 1").fetchone(),
        )
        if self._rows is not None and rows == self._rows:
            self.hits += 1
            return self._src
        self.misses += 1
        self._rows = self._src = None
        src, document = rows
        if src is None or document is None or src[0] != document[0]:
            return None
        try:
            cells = json.loads(src[1])
            if not d.cells_ok(cells) or hash_of([src[0],cells]) != src[2]:
                return None
            doc,bindings = json.loads(document[1]),json.loads(document[2])
            if type(bindings) is not dict:
                return None
            actual,values = materialize(src[0],doc,[b["address"] for b in bindings.values()])
            if canon(actual) != canon(bindings) or canon(values) != canon(cells):
                return None
        except (ValueError,TypeError,KeyError,OverflowError,AttributeError):
            return None
        self._rows, self._src = rows, (src[0],cells,src[2])
        return self._src

def authorize(path,contract,tag):
    return _authorize(path,contract,tag)


def publish(path,task,candidate,crash=None):
    return _publish(path,task,candidate,crash)


def read(path,task,candidate):
    return _read(path,task,candidate)
