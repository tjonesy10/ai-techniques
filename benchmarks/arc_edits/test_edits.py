import unittest,numpy as np
from runtime.arc_edits import edit,PROGRAMS
class TestEdits(unittest.TestCase):
    def test_bank(self):self.assertEqual(len(set(PROGRAMS)),62)
    def test_marker(self):
        g=np.array([[2,0,0,2]])
        self.assertEqual(edit(g,(0,"connect-row",1)).tolist(),[[2,10,10,2]])
    def test_conflict(self):
        self.assertIsNone(edit(np.array([[1,0,2]]),(0,"dilate4",0)))
    def test_hole(self):
        g=np.array([[2,2,2],[2,0,2],[2,2,2]])
        self.assertEqual(edit(g,(0,"holes",0)).tolist(),[[2]*3]*3)
    def test_gravity(self):
        g=np.array([[1,0,2,0]])
        self.assertEqual(edit(g,(0,"gravity-right",0)).tolist(),[[0,0,1,2]])
        self.assertEqual(edit(g,(0,"gravity-left",0)).tolist(),[[1,2,0,0]])
    def test_removal(self):
        g=np.array([[1,1,0,2]])
        self.assertEqual(edit(g,(0,"remove-min",0)).tolist(),[[1,1,0,0]])
    def test_differential(self):
        import random
        from benchmarks.arc_edits.verify import reference_edit
        r=random.Random(11)
        for n in range(60):
            g=tuple(tuple(r.randrange(4) for _ in range(n%6+1)) for _ in range(n%4+1))
            for p in PROGRAMS:
                a=edit(np.array(g),p);b=reference_edit(g,p)
                self.assertEqual(None if a is None else tuple(map(tuple,a.tolist())),b)
if __name__=="__main__":unittest.main()
