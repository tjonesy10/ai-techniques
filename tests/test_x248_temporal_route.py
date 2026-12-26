import unittest
from tools.x248_temporal_route import route, stats


class TestTemporalScope(unittest.TestCase):
    def test_group_abstention_metrics(self):
        self.assertEqual(route("  What YEAR was it?"), route("what year was it?  "))
        score = stats([True, False, True, False], [True, True, True, True])
        self.assertEqual(score["correct_route"], 0)
        self.assertEqual(score["wrong_route"], 0)
        self.assertIsNone(score["route_precision"])
        self.assertEqual(score["coverage"], 0)
        self.assertEqual(score["false_hold"], 2)
        self.assertEqual(score["ambiguity_recall"], 1)

    def test_route_and_hold_are_separate(self):
        s = stats([True, False, True, False], [False, False, True, True])
        self.assertEqual((s["correct_route"], s["wrong_route"], s["correct_hold"], s["false_hold"]), (1,1,1,1))
        self.assertEqual(s["route_precision"], .5)
        self.assertEqual(s["coverage"], .5)
