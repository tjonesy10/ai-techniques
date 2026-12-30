import copy
import sqlite3
import tempfile
import unittest
from pathlib import Path

from runtime import compound_reports as comp
from runtime import schema_reports as base
from tools.x520_compound_worker import approve_child, digest, fixture


class CompoundReportTests(unittest.TestCase):
    def test_current_source_change_and_independent_parent_contract(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "worker.db"
            schema, rows, plans, _ = fixture(52000)
            base.install(path, 1, schema, rows)
            names = ["n", "s"]
            for name, plan in zip(names, plans):
                base.set_grant(path, name, True)
                approve_child(path, name, 1, plan, 1)
            children = [base.generate(path, name)["report"] for name in names]
            b = dict(task="p", rev=1, epoch=1, schema=digest(schema), op="add",
                     children=[dict(task=n, rev=1, plan=p) for n,p in zip(names, plans)])
            self.assertEqual(comp.authorize(path, b, comp.sign(b)), "held")
            base.set_grant(path, "p", True)
            collision = copy.deepcopy(b)
            collision["children"][0]["task"] = "p"
            self.assertEqual(comp.authorize(path, collision, comp.sign(collision)), "held")
            self.assertEqual(comp.authorize(path, b, comp.sign(b)), "accepted")
            self.assertEqual(comp.authorize(path, dict(b, op="subtract"),
                                            comp.sign(dict(b, op="subtract"))), "held")
            value = sum(r[1] for r in rows)
            original = comp.generate(path, "p", children, value)["report"]
            self.assertTrue(comp.read(path, "p", original))
            rows = rows + [["north", 5]]
            base.install(path, 2, schema, rows)
            self.assertFalse(comp.read(path, "p", original))
            self.assertEqual(comp.generate(path, "p", children, value), {"status": "held"})
            children = [base.generate(path, name)["report"] for name in names]
            self.assertEqual(comp.generate(path, "p", children, value), {"status": "held"})
            result = comp.generate(path, "p", children, value + 5)
            self.assertEqual(result["status"], "publish")
            self.assertNotEqual(result["report"]["receipt"], original["receipt"])
            self.assertTrue(comp.read(path, "p", result["report"]))
            forged = dict(result["report"], value=value)
            forged["receipt"] = digest({k:v for k,v in forged.items() if k!="receipt"})
            self.assertFalse(comp.read(path, "p", forged))
            with sqlite3.connect(path) as c:
                for table in ("composite_contracts", "composite_reports"):
                    with self.assertRaises(sqlite3.IntegrityError):
                        c.execute("DELETE FROM " + table)


if __name__ == "__main__":
    unittest.main()
