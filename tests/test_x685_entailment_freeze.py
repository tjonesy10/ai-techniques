import copy
import unittest
from tools.x685_entailment_freeze import isolated, freeze, verify, digest

class FreezeTests(unittest.TestCase):
    def setUp(self):
        self.ids = ["a","b","c","d"]
        self.expected = digest(sorted([i] for i in self.ids))
        self.m = freeze(self.ids,self.expected,4,2)

    def test_duplicate_id(self):
        self.assertEqual(isolated({"dev":[("a","q",{"q"})],"train":[("a","r",{"r"})]},set()),[])

    def test_shared_text(self):
        self.assertEqual(isolated({"dev":[("a","q",{"q","x"})],"train":[("b","r",{"r","x"})]},set()),[])

    def test_prior_overlap(self):
        self.assertEqual(isolated({"dev":[("a","q",{"q","x"}),("b","r",{"r"})]},{"x"}),["b"])

    def test_roster(self):
        with self.assertRaises(ValueError):
            freeze(["a","b","c","e"],self.expected,4,2)

    def test_cross(self):
        m = {"qualification":self.m["reserve"],"reserve":self.m["qualification"]}
        with self.assertRaises(ValueError):
            verify(self.ids,m,self.expected,4,2)

    def test_member(self):
        m=copy.deepcopy(self.m)
        m["qualification"]["id_sha256"][0]="0"*64
        with self.assertRaises(ValueError):
            verify(self.ids,m,self.expected,4,2)

    def test_order(self):
        verify(self.ids[::-1],self.m,self.expected,4,2)
