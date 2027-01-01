import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from x618_fit_repair import *
class TestLearning(unittest.TestCase):
    def rows(self):
        keys=((),(b'a',),(b'a',),(b'a',),(b'a',b'a',1,False),(b'a',1,False),None)
        return [(bytes([0])*32, j.to_bytes(32,'big'),1,keys,b'b') for j in range(12)]
    def test_fallback(self):
        t=compile_base(train(self.rows()))
        k=((),(b'z',),(b'z',),(b'z',),(b'z',b'z',1,False),(b'z',1,False),None)
        self.assertEqual(apply(t,k,3,{}),b'b')
    def test_sample_order(self):
        r=self.rows();t=compile_base(train(r))
        self.assertEqual(sample(r,t,0,False,5),sample(list(reversed(r)),t,0,False,5))
        self.assertEqual(len(sample(r,t,0,False,5)),5)
        self.assertEqual(sample(r,t,0,True,5),[])
    def test_precedence(self):
        r=self.rows()[0];k=r[3]
        t=compile_base(train(self.rows()))
        self.assertEqual(apply(t,k,0,compile_rules(((1,k[4],b'c'),(1,k[4],b'd')))),b'c')
    def test_counter_parity(self):
        r=self.rows();t=train(r);c=compile_base(t)
        self.assertEqual(tuple(basepred(c,r[0][3],i) for i in range(5)),predictions(t,r[0][3]))
