import tempfile
from pathlib import Path
import unittest

from runtime import revisioned_dependency_reports as rt
from tools.x554_cargo_reports import graph


class DependencyReportTests(unittest.TestCase):
    def test_cycles_and_changed_leaf(self):
        old={"a":["a",["b"]],"b":["b",["a","c"]],"c":["c",[]],"solo":["s",[]]}
        new=dict(old,c=["new",[]])
        self.assertEqual(rt.affected(old,new)[0],{"a","b","c"})
        self.assertEqual(rt.bitsets(new),{p:rt.closure_body(new,rt.reachable(new,p)) for p in new})
        self.assertEqual(rt.affected(new,{"a":["a",["c"]],"c":["new",[]],"solo":["s",[]]})[0],{"a"})

    def test_revision_receipts_and_idempotence(self):
        one={"x":["1",[]],"y":["2",[]]}
        two={"x":["3",[]],"y":["2",[]]}
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"test.sqlite"
            self.assertEqual(rt.install(p,"r",1,"m1",one,"affected")["computed"],2)
            old=rt.snapshot(p,"r")
            self.assertEqual(rt.install(p,"r",2,"m2",two,"affected")["reused"],1)
            current=rt.snapshot(p,"r")
            self.assertEqual(old["y"]["body"],current["y"]["body"])
            self.assertNotEqual(old["y"]["receipt"],current["y"]["receipt"])
            self.assertFalse(rt.accept(current,old["y"]))
            self.assertTrue(rt.accept(current,current["y"]))
            self.assertFalse(rt.accept(current,dict(current["y"],count=True)))
            self.assertFalse(rt.accept(current,dict(current["y"],rev=2.0)))
            self.assertEqual(rt.install(p,"r",2,"m2",two,"affected")["status"],"reuse")
            with self.assertRaises(ValueError):rt.install(p,"r",2,"wrong",two,"affected")
            self.assertEqual(rt.cardinality(p,"r"),[2,4])

    def test_same_name_multiple_versions_requires_exact_address(self):
        raw=b'''version=3
[[package]]
name="a"
version="1.0"
dependencies=["b 1.0"]
[[package]]
name="b"
version="1.0"
[[package]]
name="b"
version="2.0"
'''
        g=graph(raw)
        self.assertEqual(len(g),3)
        self.assertIn(rt.canon(["b","1.0",""]),g[rt.canon(["a","1.0",""])][1])
        with self.assertRaises(ValueError):graph(raw.replace(b'"b 1.0"',b'"b"'))


if __name__=="__main__":
    unittest.main()
