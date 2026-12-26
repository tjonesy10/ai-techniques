import unittest
import numpy as np
from tools.sae_rare_factor_audit import regenerate,pursuit

class RareFactorContract(unittest.TestCase):
    def test_unique_support_groups(self):
        w,x,z,g=regenerate(10000,'skew')
        self.assertEqual(w.shape,(32,64))
        self.assertEqual(x.shape,(5120,32))
        self.assertEqual(len(set(map(tuple,g))),5120)
        self.assertTrue(np.all(np.count_nonzero(z,axis=1)==3))
        self.assertTrue(np.allclose(np.linalg.norm(w,axis=0),1))
        self.assertLess(np.count_nonzero(z[:4096,48:]),np.count_nonzero(z[:4096,:16]))
    def test_positive_pursuit(self):
        w=np.zeros((32,64),dtype=np.float32);w[:3,:3]=np.eye(3,dtype=np.float32)
        x=np.zeros((1,32),dtype=np.float32);x[0,:3]=[1,2,3]
        z,r=pursuit(x,w)
        self.assertTrue(np.array_equal(r,x))
        self.assertEqual(int(np.count_nonzero(z)),3)
if __name__=='__main__':unittest.main()
