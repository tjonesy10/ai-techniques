import unittest
from tools.x556_intent import norm, rank, offsets, source_pins
from tools.audit_x556 import adjudicate
class CompactIntentTests(unittest.TestCase):
    def test_normalization_and_pins(self):
        self.assertEqual(norm('  Ａbc\tDeF '),'abc def')
        self.assertEqual(len(source_pins()),15)
    def test_ranking_tie_and_mutation(self):
        scores=[1,1,0,0,0,0,0]
        self.assertEqual(rank(scores)[:2],[0,1])
        self.assertTrue(adjudicate([0,1],scores))
        self.assertFalse(adjudicate([1,0],scores))
    def test_offsets_no_label_evidence(self):
        self.assertEqual(offsets([],[]),[0]*7)
    def test_bias_can_change_class(self):
        scores=[[1,0,0,0,0,0,0]]*3
        b=offsets(scores,[1,1,1])
        self.assertEqual(rank([x+y for x,y in zip(scores[0],b)])[0],1)
        self.assertTrue(all(-3<=x<=3 for x in b))
