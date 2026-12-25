import tempfile,unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from pathlib import Path
from runtime.step_budget import initialize,connect,reserve,settle,abandon_stopped,snapshot,step

class PermitTests(unittest.TestCase):
    def setUp(self):
        self.d=tempfile.TemporaryDirectory()
        self.path=str(Path(self.d.name)/"test.db")
        initialize(self.path,[{"id":"j","team":"A","weights":[2]*10,"target":2}],root=64,team=64)
    def tearDown(self):self.d.cleanup()
    def test_one_pending(self):
        def take(_):
            with closing(connect(self.path)) as db:return reserve(db,"j","chunk32")
        with ThreadPoolExecutor(max_workers=2) as pool:
            a,b=pool.map(take,range(2))
        self.assertEqual(sum(x is not None for x in (a,b)),1)
        abandon_stopped(self.path,"j")
        self.assertEqual(step(self.path,"j","chunk32"),(2,"1"))
        self.assertIsNone(step(self.path,"j","chunk32"))
        p=snapshot(self.path)["permits"]
        self.assertEqual([r[4] for r in p],[32,2])
    def test_bad_receipt_rollback(self):
        with closing(connect(self.path)) as db:
            seq,_,_,_,_=reserve(db,"j","chunk32")
            for used,result in [(0,None),(33,None),(3,"1"),(3,"unsat"),(3,None)]:
                with self.assertRaises(ValueError):settle(db,"j",seq,used,result,"chunk32")
            self.assertEqual(snapshot(self.path)["permits"][0][5],"pending")
            settle(db,"j",seq,2,"1","chunk32")
            with self.assertRaises(ValueError):settle(db,"j",seq,2,"1","chunk32")
    def test_root_headroom(self):
        with closing(connect(self.path)) as db:
            self.assertIsNone(reserve(db,"j","whole-settle"))
            self.assertIsNotNone(reserve(db,"j","chunk128"))
        self.assertEqual(snapshot(self.path)["permits"][0][3],64)
if __name__=="__main__":unittest.main()
