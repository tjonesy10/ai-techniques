import unittest
from tools.x202_run import anchors,group
from tools.x202_audit import derive,expected,stats
class PeerDiagnostic(unittest.TestCase):
 def test_plan(self):
    length={f'k/{i}':1+i%20 for i in range(64)}
    a=anchors(length);b,order=derive(length);self.assertEqual(a,b);self.assertEqual(len(a),48)
    for k in a:
        for c in ('tight','pad256','replicated','short','long','reversed'):self.assertEqual(group(k,length,c),expected(k,c,length,order))
 def test_stats(self):
    a={'logits':[1.,2.,3.],'stance':'NEI','gate':None};b={'logits':[1.,4.,3.],'stance':'SUPPORT','gate':None}
    self.assertEqual(stats([(a,b)])['decision_flips'],1)
