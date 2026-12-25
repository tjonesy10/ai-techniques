import tempfile,unittest
from pathlib import Path
from contextlib import closing
from runtime import graph_schedule as r

class GraphPermitTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.path=str(Path(self.temp.name)/"db")
        self.task={"id":"j01","team":"B","start":0,"end":2,"blocked":[]}
        r.initialize(self.path,[self.task],"fifo")
    def tearDown(self):self.temp.cleanup()
    def test_binding_and_replay(self):
        with closing(r.connect(self.path)) as db:
            seq,j,p,c,q,h=r.reserve(db);self.assertIsNone(r.reserve(db))
            out,u,answer=r.advance(self.task,r.initial(self.task),q)
            with self.assertRaises(ValueError):r.settle(db,seq,"wrong",out,u,answer)
            db.execute("UPDATE config SET policy='rr'")
            with self.assertRaises(ValueError):r.settle(db,seq,h,out,u,answer)
            db.execute("UPDATE config SET policy='fifo'")
            self.assertEqual(r.settle(db,seq,h,out,u,answer),"released")
            with self.assertRaises(ValueError):r.settle(db,seq,h,out,u,answer)
    def test_revoke(self):
        with closing(r.connect(self.path)) as db:
            seq,j,p,c,q,h=r.reserve(db);r.rotate_if_first(db,seq,j)
            out,u,answer=r.advance(self.task,r.initial(self.task),q)
            self.assertEqual(r.settle(db,seq,h,out,u,answer),"revoked")
            self.assertIsNone(r.reserve(db))
        self.assertIsNone(r.snapshot(self.path)["jobs"][0][6])
    def test_invalid_path(self):
        with closing(r.connect(self.path)) as db:
            seq,j,p,c,q,h=r.reserve(db)
            out,u,answer=r.advance(self.task,r.initial(self.task),q)
            self.assertEqual(r.settle(db,seq,h,out,u,[0,2]),"invalid")
        self.assertIsNone(r.snapshot(self.path)["jobs"][0][6])
    def test_abandoned_charge(self):
        with closing(r.connect(self.path)) as db:
            seq,*_=r.reserve(db)
        r.abandon_stopped(self.path,seq)
        r.step(self.path)
        p=r.snapshot(self.path)["permits"]
        self.assertEqual([x[4] for x in p],[16,3])

if __name__=="__main__":unittest.main()
