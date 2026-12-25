import unittest
from itertools import combinations
from src.strips import Action,replay
from src.plan_repair import requirements,bridge
def f(*names):return frozenset((x,) for x in names)
A=(Action(("a",),f("p"),f("q"),f("p")),Action(("b",),f("q"),f("r"),f("q")),Action(("c",),f("s"),f("p"),f("s")))
class RepairTest(unittest.TestCase):
    def test_regression_matches_replay_exhaustively(self):
        tail=(("a",),("b",));goal=f("r")
        req=requirements(goal,A,tail)
        for n in range(5):
            for names in combinations("pqrs",n):
                state=f(*names)
                for i,need in enumerate(req):
                    r=replay(state,goal,A,tail[i:])
                    self.assertEqual(need is not None and need<=state,r["valid"] and r["goal"])
    def test_bridge_skips_obsolete(self):
        self.assertEqual(bridge(f("q"),f("r"),A,(("a",),("b",)))["plan"],(("b",),))
    def test_bridge_restores_missing_precondition(self):
        self.assertEqual(bridge(f("s"),f("r"),A,(("a",),("b",)))["plan"],(("c",),("a",),("b",)))
    def test_impossible_regression(self):
        self.assertIsNone(requirements(f("p"),A,(("a",),))[0])
