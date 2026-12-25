import unittest
from runtime.map_memory import Map
class TestMap(unittest.TestCase):
    def test_detour(self):
        g=Map([".....",".@@@.","....."]);a,t,c=g.landmarks()
        p,n=g.astar(5,9,t);q,m=g.astar(5,9)
        self.assertEqual(len(p),7);self.assertEqual(len(q),7);self.assertEqual(c,4*12)
    def test_unreachable(self):
        g=Map([".@."])
        with self.assertRaises(ValueError):g.astar(0,2)
if __name__=="__main__":unittest.main()
