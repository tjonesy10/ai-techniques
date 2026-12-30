"""Frozen integration replay over the actual SQLite schema and compound workers."""
import copy
import hashlib
import json
import operator
import os
import random
import resource
import sqlite3
import sys
import tempfile
import time
from collections import Counter
from pathlib import Path

from runtime import compound_reports as comp
from runtime import schema_reports as base

OPS = ("add", "subtract", "multiply")
REFERENCE = dict(add=operator.add, subtract=operator.sub, multiply=operator.mul)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def fixture(seed):
    rng = random.Random(seed)
    schema = dict(table="site_results", columns=[["site", "text"], ["units", "int"]])
    rows = [[site, rng.randrange(1, 25)] for site in ("north", "south") for _ in range(6)]
    plans = [dict(filter="site", value=s, agg="sum", measure="units") for s in ("north", "south")]
    op = OPS[(seed - 52000) // 4]
    return schema, rows, plans, op


def approve_child(path, child, rev, plan, epoch):
    d = base.open_offer(path, child, rev, "Fixture child report", [plan])["digest"]
    b = dict(task=child, rev=rev, offer=d, epoch=epoch, mode="select", plan=plan)
    assert base.approve(path, b, base.sign(b)) == {"status": "accepted"}
    return b


def sql_count(path, table):
    with sqlite3.connect(path) as c:
        return c.execute("SELECT COUNT(*) FROM " + table).fetchone()[0]


def fork_exit(path, children, value, phase, code):
    pid = os.fork()
    if pid == 0:
        try:
            comp.generate(path, "parent", children, value, crash=phase)
            os._exit(100)
        except BaseException:
            os._exit(101)
    _, status = os.waitpid(pid, 0)
    assert os.WIFEXITED(status) and os.WEXITSTATUS(status) == code


def audit(report, contract, schema, rows, approvals, version):
    # Independent source scan and operation; hash and exact data binding.
    values = [sum(row[1] for row in rows if row[0] == site)
              for site in ("north", "south")]
    expected_children = []
    for child, value, approval in zip(contract["children"], values, approvals):
        q = dict(task=child["task"], rev=child["rev"], version=version, schema=digest(schema),
                 source=digest([schema, rows]), plan=child["plan"], value=value, approval=digest(approval))
        expected_children.append(dict(q, receipt=digest(q)))
    expected = dict(task="parent", rev=contract["rev"], version=version, schema=digest(schema),
                    source=digest([schema, rows]), contract=digest(contract), op=contract["op"],
                    children=expected_children, value=REFERENCE[contract["op"]](*values))
    assert report == dict(expected, receipt=digest(expected))


def replay(reverse=False):
    cpu0 = time.process_time()
    wall0 = time.perf_counter()
    child0 = resource.getrusage(resource.RUSAGE_CHILDREN)
    counts = Counter()
    history = {}
    with tempfile.TemporaryDirectory() as tmp:
        for seed in sorted(range(52000, 52012), reverse=reverse):
            path = Path(tmp) / f"{seed}.db"
            schema, rows, plans, op = fixture(seed)
            names = ["child-north", "child-south"]
            value = REFERENCE[op](*(sum(r[1] for r in rows if r[0] == site) for site in ("north", "south")))
            assert base.install(path, 1, schema, rows) == digest([schema, rows])
            approvals = []
            for name, plan in zip(names, plans):
                assert base.set_grant(path, name, True) == 1
                approvals.append(approve_child(path, name, 1, plan, 1))
            children = [base.generate(path, name)["report"] for name in names]
            def contract(rev, epoch, child_rev):
                return dict(task="parent", rev=rev, epoch=epoch, schema=digest(schema), op=op,
                            children=[dict(task=name, rev=r, plan=p)
                                      for name, r, p in zip(names, (child_rev, 1), plans)])
            b = contract(1, 1, 1)
            assert base.set_grant(path, "parent", True) == 1
            assert comp.generate(path, "parent", children, value) == {"status": "held"}
            counts["missing_parent"] += 1
            assert comp.authorize(path, b, "wrong") == "held"
            assert comp.authorize(path, dict(b, children=b["children"][:1]), comp.sign(b)) == "held"
            counts["bad_contract"] += 2
            assert comp.authorize(path, b, comp.sign(b)) == "accepted"
            assert comp.authorize(path, b, comp.sign(b)) == "replay"
            records = []
            def settle(expected, version):
                r = comp.generate(path, "parent", children, value)
                assert r["status"] == expected
                audit(r["report"], b, schema, rows, approvals, version)
                assert comp.read(path, "parent", r["report"])
                assert comp.generate(path, "parent", children, value) == dict(status="reuse", report=r["report"])
                records.append(r["report"])
                counts["committed"] += 1
                counts["replay"] += 1
                return r["report"]
            fork_exit(path, children, value, "before", 77)
            assert sql_count(path, "composite_reports") == 0
            counts["rollback_exit"] += 1
            first = settle("publish", 1)
            mutations = [(copy.deepcopy(children), value + 1),
                         (copy.deepcopy(children), value),
                         (copy.deepcopy(children), value),
                         (children[::-1], value),
                         (copy.deepcopy(children), value),
                         (children[:1], value)]
            for i, field in ((1, "value"), (2, "approval"), (4, "source")):
                r = mutations[i][0][0]
                r[field] = r[field] + 1 if field == "value" else "0" * 64
                r["receipt"] = digest({k:v for k,v in r.items() if k != "receipt"})
            for offered, pred in mutations:
                counts["final_only_bad_accept"] += pred == value
                assert comp.generate(path, "parent", offered, pred) == {"status": "held"}
                counts["mutants_held"] += 1
            # Even an identical source value changes current evidence identity.
            base.install(path, 2, schema, rows)
            assert not comp.read(path, "parent", first)
            assert comp.generate(path, "parent", children, value) == {"status": "held"}
            old = children
            children = [base.generate(path, name)["report"] for name in names]
            assert comp.generate(path, "parent", [children[0], old[1]], value) == {"status": "held"}
            counts["stale_holds"] += 3
            fork_exit(path, children, value, "after", 93)
            assert sql_count(path, "composite_reports") == 2
            counts["postcommit_exit"] += 1
            second = settle("reuse", 2)
            assert base.set_grant(path, names[0], False) == 2
            assert not comp.read(path, "parent", second)
            assert comp.generate(path, "parent", children, value) == {"status": "held"}
            assert base.set_grant(path, names[0], True) == 3
            assert comp.generate(path, "parent", children, value) == {"status": "held"}
            assert base.generate(path, names[0]) == {"status": "held"}
            counts["child_grant_holds"] += 4
            approvals[0] = approve_child(path, names[0], 2, plans[0], 3)
            children[0] = base.generate(path, names[0])["report"]
            assert comp.generate(path, "parent", children, value) == {"status": "held"}
            counts["old_contract_held"] += 1
            b = contract(2, 1, 2)
            assert comp.authorize(path, b, comp.sign(b)) == "accepted"
            third = settle("publish", 2)
            assert base.set_grant(path, "parent", False) == 2
            assert not comp.read(path, "parent", third)
            assert comp.generate(path, "parent", children, value) == {"status": "held"}
            assert base.set_grant(path, "parent", True) == 3
            assert not comp.read(path, "parent", third)
            assert comp.generate(path, "parent", children, value) == {"status": "held"}
            counts["parent_grant_holds"] += 4
            b = contract(3, 3, 2)
            assert comp.authorize(path, b, comp.sign(b)) == "accepted"
            fourth = settle("publish", 2)
            assert all(not comp.read(path, "parent", r) for r in (first, second, third))
            assert len({r["receipt"] for r in records}) == 4
            with sqlite3.connect(path) as c:
                retained = [json.loads(r[0]) for r in c.execute(
                    "SELECT body FROM composite_reports ORDER BY rev,version")]
                assert retained == records
                assert c.execute("SELECT COUNT(*) FROM composite_contracts").fetchone()[0] == 3
                assert c.execute("SELECT COUNT(*) FROM reports").fetchone()[0] == 5
                assert c.execute("SELECT COUNT(*) FROM approvals").fetchone()[0] == 3
            counts["history_checked"] += 4
            history[seed] = records
    child1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    return dict(counts=dict(counts), history=history, parent_cpu=time.process_time()-cpu0,
                child_cpu=child1.ru_utime+child1.ru_stime-child0.ru_utime-child0.ru_stime,
                wall=time.perf_counter()-wall0)


def main(path):
    a, b = replay(), replay(True)
    c = a["counts"]
    gates = [
        c["committed"] == c["replay"] == 48,
        c["rollback_exit"] == c["postcommit_exit"] == 12,
        c["mutants_held"] == 72 and c["final_only_bad_accept"] >= 48,
        c["stale_holds"] == 36 and c["child_grant_holds"] == 48 and c["old_contract_held"] == 12,
        c["parent_grant_holds"] == 48 and c["history_checked"] == 48 and c["bad_contract"] == 24,
        c == b["counts"] and a["history"] == b["history"]
    ]
    report = dict(gates=gates, replays=[a,b], trace_digest=digest(a["history"]))
    Path(path).write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
    print(json.dumps(dict(gates=gates, counts=c, wall=[a["wall"],b["wall"]], digest=report["trace_digest"])))


if __name__ == "__main__":
    main(sys.argv[1])
