import unittest
from tools.x204_run import anchors,CONDS,group
from tools.x202_audit import derive,expected
class FP32Control(unittest.TestCase):
 def test_anchor_subset(self):
    length={f'k/{i}':i%20+1 for i in range(64)}
    a=anchors(length);b,o=derive(length);self.assertEqual(len(a),24);self.assertTrue(set(a)<=set(b))
    for k in a:
        for c in CONDS:self.assertEqual(group(k,length,c),expected(k,c,length,o))
