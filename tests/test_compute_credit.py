import tempfile,unittest
from pathlib import Path
from runtime.compute_credit import Job,initialize,submit,snapshot

class ComputeCreditTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.path=Path(self.tmp.name)/"budget.db"
        self.a=Job("a","A","first",2)
        self.b=Job("b","A","second",2)
        self.c=Job("c","B","third",2)
        initialize(self.path,(4,3,3),[self.a,self.b,self.c])
    def tearDown(self):self.tmp.cleanup()
    def test_team_and_root_caps(self):
        self.assertEqual(submit(self.path,self.a)["state"],"new")
        self.assertEqual(submit(self.path,self.b)["state"],"held")
        self.assertEqual(submit(self.path,self.c)["state"],"new")
        self.assertEqual(len(snapshot(self.path)["attempts"]),2)
    def test_repeat_no_new_charge(self):
        a=submit(self.path,self.a);before=snapshot(self.path)
        b=submit(self.path,self.a)
        self.assertEqual(b,{"state":"published","result":a["result"]})
        self.assertEqual(snapshot(self.path),before)
    def test_immutable_binding(self):
        before=snapshot(self.path)
        for bad in [Job("a","A","bad",2),Job("a","B","first",2),Job("a","A","first",1),Job("unknown","A","first",1)]:
            with self.assertRaises(ValueError):submit(self.path,bad)
        self.assertEqual(snapshot(self.path),before)
    def test_invalid_units(self):
        for units in (0,-1,True,1.5):
            with self.assertRaises(ValueError):Job("x","A","task",units)
    def test_invalid_policy(self):
        with self.assertRaises(ValueError):submit(self.path,self.a,"unexpected")
        self.assertEqual(snapshot(self.path)["attempts"],[])

if __name__=="__main__":unittest.main()
