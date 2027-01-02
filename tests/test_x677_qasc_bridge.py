import unittest
from tools import x677_qasc_bridge as m

class TestBridge(unittest.TestCase):
    def setUp(self):
        self.rows={"a":("hash",["Question","A is B","B is C",list("abcdefgh")]),"b":("other",["Q","X","Y",list("abcdefgh")])}
        self.annotations={"a":["supported",2,["B","B"]],"b":["insufficient",None,[]]}
    def test_controls(self):
        actual=m.bind(self.rows,self.annotations)
        self.assertTrue(all(m.controls(self.rows,actual).values()))
    def test_nonunique(self):
        with self.assertRaises(ValueError):m.bind({"a":("hash",["Q","B B","B",list("abcdefgh")])},{"a":self.annotations["a"]})
    def test_booleans(self):
        self.annotations["a"][1]=True
        with self.assertRaises(ValueError):m.bind(self.rows,self.annotations)
    def test_missing_row(self):
        del self.annotations["b"]
        with self.assertRaises(ValueError):m.bind(self.rows,self.annotations)
