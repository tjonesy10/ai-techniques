import unittest
from tools.robust_world_model import conjunction,table,posterior
from tools.robust_world_model_audit import fit
class RobustTests(unittest.TestCase):
    def test_likelihood(self):
        a=conjunction(1);b=conjunction(2)
        p=posterior([a,b],[(1,1),(2,0)])
        self.assertEqual(p["min_mismatch"],0)
        self.assertEqual(p["propose"][1],1)
        self.assertEqual(p["propose"][2],0)
        f,m,_,_,_=fit({frozenset(s for s in range(32) if a>>s&1),frozenset(s for s in range(32) if b>>s&1)},[(1,1),(2,0)],[1,2])
        self.assertEqual(m,0)
        self.assertAlmostEqual(p["prob"][1],f[1][0])
        self.assertTrue(table(lambda s:s==3)&(1<<3))
