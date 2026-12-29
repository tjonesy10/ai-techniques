import unittest
import numpy as np
from runtime.wsp_hidden import Machine,words
from runtime.wsp_conformance import canonical_tables,validate

class ConformanceTests(unittest.TestCase):
    def test_bfs_numbering(self):
        rows=set(canonical_tables(3))
        self.assertIn((1,2,0,1,0,2),rows)
        self.assertNotIn((2,1,0,1,0,2),rows)
        self.assertNotIn((0,0,1,1,2,2),rows)
    def test_confirm_or_reject_and_hold(self):
        qs=words(2)
        zero=Machine(((0,0),),(0,))
        change=Machine(((0,1),(1,1)),(0,1))
        pred=np.array([[m.trace(w)[-1] for w in qs] for m in (zero,change)])
        for teacher,expected in [(zero,'certify'),(change,'reject')]:
            status,probes,remaining=validate(pred,pred[0],np.arange(2),[],qs,teacher,'challenge',1,range(len(qs)))
            self.assertEqual(status,expected)
            self.assertEqual(probes[0][0],2)
        status,_,_=validate(pred,pred[0],np.arange(2),[],qs,zero,'challenge',0,range(len(qs)))
        self.assertEqual(status,'hold')

if __name__=='__main__':unittest.main()
