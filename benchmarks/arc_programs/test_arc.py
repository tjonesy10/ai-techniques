import unittest
from runtime.arc_programs import solve
class TestArc(unittest.TestCase):
    def test_composition(self):
        from runtime.arc_programs import candidate
        import numpy as np
        a=np.array([[1,2,3],[4,5,6]])
        b=np.array([[3,3,6,6],[3,3,6,6],[2,2,5,5],[2,2,5,5],[1,1,4,4],[1,1,4,4]])
        c,_=candidate(("r90","scale2"),[(a,b)],[a])
        self.assertEqual(c["prediction"],[b.tolist()])
    def test_exact_copy(self):
        t={"train":[{"input":[[1,2]],"output":[[1,2]]}],"test":[[[3,4]]]}
        self.assertEqual(solve(t)["policies"]["shallow"]["prediction"],t["test"])
    def test_recolor(self):
        t={"train":[{"input":[[1,2]],"output":[[7,8]]}],"test":[[[2,1]]]}
        self.assertEqual(solve(t)["policies"]["shallow"]["prediction"],[[[8,7]]])
if __name__=="__main__":unittest.main()
