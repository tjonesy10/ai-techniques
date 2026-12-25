import tempfile,unittest
from pathlib import Path
from dataclasses import replace
from runtime import typed_portfolio as rt

class TypedTest(unittest.TestCase):
    def test_checked_release_and_replay(self):
        with tempfile.TemporaryDirectory() as d:
            p=str(Path(d)/"db")
            t=rt.Task("p","A","path",{"start":0,"end":2,"edges":[[0,1],[1,2]]})
            rt.setup(p,(10,10,10),[t])
            rt.artifact(p,t,"cheap")
            self.assertEqual(rt.release(p,t,"cheap")["state"],"invalid")
            rt.artifact(p,t,"exact")
            self.assertEqual(rt.release(p,t,"exact")["state"],"released")
            self.assertEqual(rt.release(p,t,"exact")["state"],"replay")
            rt.rotate(p,t)
            self.assertEqual(rt.release(p,t,"exact")["state"],"historical")
            for bad in (replace(t,epoch=3),replace(t,team="B"),replace(t,kind="subset"),
                        replace(t,inputs={}),replace(t,id="unknown")):
                with self.assertRaises(ValueError):rt.artifact(p,bad,"exact")
    def test_stale_receipt_and_budget(self):
        with tempfile.TemporaryDirectory() as d:
            p=str(Path(d)/"db")
            t=rt.Task("p","A","subset",{"values":[1,2,3],"target":1})
            rt.setup(p,(3,3,3),[t])
            rt.artifact(p,t,"cheap");rt.rotate(p,t)
            self.assertEqual(rt.release(p,t,"cheap")["state"],"revoked")
            self.assertEqual(rt.artifact(p,t,"exact")["state"],"held")
            self.assertEqual(len(rt.snapshot(p)["releases"]),0)
    def test_receipt_without_correct_binding(self):
        from runtime import compute_credit as credit
        with tempfile.TemporaryDirectory() as d:
            p=str(Path(d)/"db")
            t=rt.Task("p","A","subset",{"values":[1,2,3],"target":1})
            rt.setup(p,(10,10,10),[t])
            credit.submit(p,rt.job(t,"cheap"),work_fn=lambda p,u: '{"payload":{},"answer":[0]}')
            with self.assertRaises(ValueError):rt.release(p,t,"cheap")

if __name__=="__main__":unittest.main()
