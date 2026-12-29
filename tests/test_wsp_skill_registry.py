import tempfile
import unittest
from pathlib import Path
from runtime.wsp_skill_registry import Registry
from tools.x481_skill import select,split_rows

class RegistryTests(unittest.TestCase):
    def test_scope_revision_and_reopen(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db"
            r=Registry(p)
            a=r.promote("a","e",[],"b",0)
            b=r.promote("b","e",[],"b",0)
            self.assertTrue(r.current("a",a))
            self.assertFalse(r.current("b",a))
            c=r.promote("a","e2",[],"b",1)
            self.assertIsNone(r.promote("a","e3",None,"x",1))
            r.close()
            r=Registry(p)
            self.assertFalse(r.current("a",a))
            self.assertTrue(r.current("a",c))
            self.assertTrue(r.current("b",b))
            self.assertFalse(r.current("a","bad"))
            r.close()
    def test_disagreement(self):
        ps=[[("slice",0,("abs",0,0),("abs",1,0),"id")],[("lit","a")]]
        self.assertEqual(select("active",ps,[("a",),("b",)]),("b",))
    def test_split_conflict(self):
        self.assertEqual(split_rows([{"Input":["x"],"Output":"y"},{"Input":["x"],"Output":"z"}])[1],"conflict")
