import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from x507_rank import candidates, encode, normalized, inventory_complete, feature, global_features
from x507_verify import decode, result
class DecisionTest(unittest.TestCase):
    def test_pairs(self):
        r={'nums':[4,10,2],'body':'4 boxes with 10 pieces and 2 extras','question':'How many pieces total?'}
        cs=candidates(r)
        self.assertIn(('sub',1,0),cs)
        self.assertNotIn(('sub',0,1),cs)
        self.assertNotIn(('add',1,0),cs)
        self.assertIn(('div',1,2),cs)
        for c in cs:
            self.assertEqual(c,decode(encode(c,[2,1,0]),r['nums'],True))
            self.assertEqual(c,normalized(encode(c,[2,1,0]),r,[2,1,0]))
            self.assertIsNotNone(result(c,r['nums']))
            self.assertTrue(feature(r,c,global_features(r)))
        self.assertTrue(inventory_complete(r['nums'],[2,10,4]))
        self.assertFalse(inventory_complete(r['nums'],[2,10]))
        self.assertFalse(inventory_complete(r['nums'],[2,10,4,4]))
