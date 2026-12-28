"""Restricted schema-bound equivalence, not general SQL validation."""
import itertools
import json
import sqlite3
import time
import sys
from pathlib import Path

QUERIES = list(itertools.product(("*", "a", "b"), (None, ("a", 0), ("a", 1), ("b", 0), ("b", 1))))
COLUMNS = ("a", "b")

def norm(q, flags):
    col, where = q
    terms = set()
    if where:
        terms.add((where[0], "eq", where[1]))
    if col != "*" and not flags[COLUMNS.index(col)] and (where is None or where[0] != col):
        terms.add((col, "nonnull", None))
    return frozenset(terms)

def contribution(q, row):
    col, where = q
    return int((where is None or row[COLUMNS.index(where[0])] == where[1]) and
               (col == "*" or row[COLUMNS.index(col)] is not None))

def decide(q, r, schema, evidence):
    if evidence != schema:
        return "unknown", None
    flags = schema[1]
    if norm(q, flags) == norm(r, flags):
        return "proven", None
    for row in itertools.product(*[(0, 1) if f else (None, 0, 1) for f in flags]):
        if contribution(q, row) != contribution(r, row):
            return "disproven", row
    return "unknown", None

def main(path):
    w, c = time.perf_counter(), time.process_time()
    out = []
    for flags in itertools.product((False, True), repeat=2):
        schema = (2, flags)
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE t (a INTEGER%s, b INTEGER%s)" % tuple(" NOT NULL" if f else "" for f in flags))
        db.execute("INSERT INTO t VALUES(0,0)")
        def sql(q):
            col, where = q
            return db.execute(f"SELECT COUNT({col}) FROM t" + (f" WHERE {where[0]}=?" if where else ""), (where[1],) if where else ()).fetchone()[0]
        for i, q in enumerate(QUERIES):
            for j, r in enumerate(QUERIES):
                base = sql(q) == sql(r)
                for arm, evidence in (("current",schema),("stale",(1,flags)),("false",(2,(not flags[0],flags[1])))):
                    verdict, witness = decide(q,r,schema,evidence)
                    out.append(dict(flags=flags,i=i,j=j,arm=arm,base=base,verdict=verdict,witness=witness))
        db.close()
    Path(path).write_text("".join(json.dumps(x,sort_keys=True)+"\n" for x in out))
    print(json.dumps(dict(cases=len(out),cpu_s=time.process_time()-c,wall_s=time.perf_counter()-w)))
if __name__=="__main__":
    main(sys.argv[1])
