import unittest
from tools.x368_cold_routing import pair
class ColdRouting(unittest.TestCase):
    def test_two_orders_combine_semantic_not_label(self):
        a,b="0"*64,"f"*64
        # Opposite letter, same underlying candidate.
        rows=[dict(id="case",order=0,options=[a,b],logits=[5.,1.]),
              dict(id="case",order=1,options=[b,a],logits=[1.,5.])]
        res=pair(rows)["case"]
        self.assertEqual(res["choice"],a)
        self.assertAlmostEqual(res["gap"],0)
    def test_partial_and_tie(self):
        a,b="0"*64,"f"*64
        rows=[dict(id="case",order=0,options=[a,b],logits=[0.,0.]),
              dict(id="case",order=1,options=[b,a],logits=[0.,0.])]
        self.assertEqual(pair(rows[:1]),{})
        self.assertEqual(pair(rows)["case"]["choice"],a)
