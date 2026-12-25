import unittest
from runtime.map_staging import Planner
class TestStaging(unittest.TestCase):
    def test_no_sunk_cost(self):
        g=Planner([".....","....."],"staged")
        for _ in range(100):self.assertEqual(g.solve(0,9)["buy"],0)
    def test_trigger_and_reset(self):
        g=Planner([".....","....."],"staged")
        g.excess=20;g.done=1
        self.assertEqual(g.solve(0,9)["buy"],1)
        self.assertEqual(g.solve(0,9)["buy"],0)
    def test_bulk(self):
        g=Planner([".....","....."],"bulk")
        g.excess=80;g.done=1
        r=g.solve(0,9)
        self.assertEqual(r["setup"],40);self.assertEqual(r["buy"],4)
if __name__=="__main__":unittest.main()
