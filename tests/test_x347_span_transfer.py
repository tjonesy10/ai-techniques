import unittest
from types import SimpleNamespace
from tools.x347_neural_span_transfer import span,f1,packed,unpack,score_row
class TestSpanTransfer(unittest.TestCase):
    def test_only_source_and_null(self):
        e=SimpleNamespace(ids=[0,8,2,9,10,2],sequence_ids=[None,0,None,1,1,None],offsets=[(0,0),(0,1),(0,0),(0,3),(4,7),(0,0)])
        a,b,i,j,s,n=span(e,[3,99,0,1,4,99],[2,99,0,8,1,99],"cat dog")
        self.assertEqual((a,b,i,j,s,n),(0,3,3,3,9,5))
    def test_tie_earliest(self):
        e=SimpleNamespace(ids=[0,8,9],sequence_ids=[None,1,1],offsets=[(0,0),(0,3),(4,7)])
        self.assertEqual(span(e,[0,1,1],[0,1,1],"cat dog")[:4],(0,3,1,1))
    def test_f1(self):
        self.assertEqual(f1("the cat", "cat"),1)
        self.assertAlmostEqual(f1("cat dog", "cat"),2/3)
    def test_lossless_logits(self):
        try:import numpy as np
        except ImportError:self.skipTest("numpy optional")
        a=np.array([0.1234567,-8.5],dtype="float32");b=np.array([2.,3.],dtype="float32")
        self.assertTrue(np.array_equal(unpack(packed(a,b),2),[a,b]))
if __name__=="__main__":unittest.main()
