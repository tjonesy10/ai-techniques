import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from x557_cascade import margin,nli_decision
from audit_x557 import neural,top
class CascadeTest(unittest.TestCase):
    def test_ties(self):
        self.assertEqual(margin([2,2,1,0,0,0,0]),0)
        self.assertEqual(top([2,2,1,0,0,0,0]),(0,0))
    def test_absolute_and_margin(self):
        for row,decision in [([[4,3,0]]*7,None),([[0,3,0],[0,2.1,0]]+[[0,0,0]]*5,None),([[0,3,0],[0,2,0]]+[[0,0,0]]*5,0)]:
            self.assertEqual(nli_decision(row),decision)
            self.assertEqual(neural(row)[0],decision)
