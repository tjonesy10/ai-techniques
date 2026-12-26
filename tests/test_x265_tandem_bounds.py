import unittest
from tools.x265_tandem_bounds import certify
class TestBounds(unittest.TestCase):
    def test_certificates(self):
        outcomes={"A":(7,"reached"),"B":(9,"reached"),"C":(None,"deadlock")}
        def decide(lo,hi,out=outcomes):
            return certify(out,"D",{"status":"cap","frontier_bound":lo,"upper_steps":hi})[:2]
        self.assertEqual(decide(7,None),("A","matching_bound"))
        self.assertEqual(decide(6,6),("D","shorter_witness"))
        self.assertEqual(decide(6,None),(None,"unresolved"))
        self.assertEqual(decide(8,None),(None,"unresolved"))
        self.assertEqual(decide(7,None,{**outcomes,"B":(7,"reached")}),(None,"unresolved"))
        self.assertEqual(decide(6,6,{**outcomes,"B":(None,"cap")}),(None,"unresolved"))
        self.assertEqual(decide(1,3,{"A":(None,"deadlock")} ),("D","shorter_witness"))
        self.assertEqual(decide(1,None,{"A":(None,"deadlock")} ),(None,"unresolved"))
