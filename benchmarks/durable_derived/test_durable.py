import tempfile,unittest
from pathlib import Path
from durable_derived import Store
from derived_memory import View,digest
class TestStore(unittest.TestCase):
    def test_receipts_and_revision(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db";m=Store(p,[View(0,"sum")],"scoped",{1:(0,2,0)})
            a=m.read("q",0,0);self.assertTrue(a["fresh"])
            e=m.apply("e",0,[(2,None,(0,3,0))]);self.assertFalse(e["replay"])
            self.assertTrue(m.apply("e",0,[(2,None,(0,3,0))])["replay"])
            self.assertFalse(m.read("q",0,0)["fresh"])
            self.assertEqual(m.read("q2",0,1)["answer"],digest(5))
            with self.assertRaises(ValueError):m.apply("e",0,[])
            with self.assertRaises(ValueError):m.read("q2",0,0)
            m.close()
    def test_rollback(self):
        with tempfile.TemporaryDirectory() as d:
            m=Store(Path(d)/"db",[View(0,"sum")],"scoped",{1:(0,2,0)})
            m.read("q",0,0)
            with self.assertRaises(ValueError):m.apply("e",0,[(1,(0,2,0),(0,3,0)),(1,(0,2,0),None)])
            self.assertEqual(m.revision(),0)
            self.assertEqual(m.read("q2",0,0)["answer"],digest(2));m.close()
    def test_policy_binding(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/"db";m=Store(p,[View(0,"sum")],"scoped",{});m.close()
            with self.assertRaises(ValueError):Store(p,[View(0,"count")],"scoped")
    def test_metadata_reuse(self):
        with tempfile.TemporaryDirectory() as d:
            m=Store(Path(d)/"db",[View(0,"sum")],"scoped",{1:(0,2,0)})
            m.read("q",0,0);m.apply("e",0,[(1,(0,2,0),(0,2,1))])
            self.assertTrue(m.read("q2",0,1)["hit"]);m.close()
if __name__=="__main__":unittest.main()
