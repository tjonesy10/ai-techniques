import unittest,numpy as np
from runtime.arc_objects import parse,select,project,solve
class TestObjects(unittest.TestCase):
    def test_connectivity(self):
        g=np.array([[1,0],[0,1]])
        self.assertEqual(len(parse(g,(0,4,0))[1]),2)
        self.assertEqual(len(parse(g,(0,8,0))[1]),1)
    def test_group(self):
        g=np.array([[1,2]])
        self.assertEqual(len(parse(g,(0,4,0))[1]),2)
        self.assertEqual(len(parse(g,(0,4,1))[1]),1)
    def test_tie(self):
        g=np.array([[1,0,1]])
        _,o=parse(g,(0,4,0))
        self.assertIsNone(select(g,o,"largest"))
        self.assertIsNone(select(g,o,"unique-shape"))
    def test_projection(self):
        g=np.array([[1,1,1],[1,2,1],[1,1,1]])
        bg,o=parse(g,(0,4,0));s=select(g,o,"largest")
        self.assertEqual(project(g,bg,s,"masked-crop").tolist(),[[1,1,1],[1,0,1],[1,1,1]])
        self.assertEqual(project(g,bg,s,"raw-crop").tolist(),g.tolist())
    def test_induction(self):
        task={"train":[{"input":[[1,1,0,2],[0,0,0,0]],"output":[[1,1]]},{"input":[[3,0,4,4]],"output":[[4,4]]}],"test":[[[5,0,6,6]]]}
        self.assertTrue(any(c["prediction"]==[[[6,6]]] for c in solve(task)["object"]["candidates"]))
if __name__=="__main__":unittest.main()
