import copy
import unittest
from tools import x678_qasc_bridge_grade as m, x677_qasc_bridge as b

class TestGrade(unittest.TestCase):
    def setUp(self):
        self.rows={"a":("h",["Q","A is B","B is C",list("ABCDEFGH")]),"b":("i",["Q","x","y",list("ABCDEFGH")])}
        self.d=b.bind(self.rows,{"a":["supported",2,["B","B"]],"b":["insufficient",None,[]]})
        self.data=[dict(id=i,answerKey="F",choices={"label":list("ABCDEFGH"),"text":list("HGFEDCBA")}) for i in self.rows]
    def test_label_order(self):
        self.assertEqual(m.targets(self.rows,self.data),{"a":"C","b":"C"})
        r=m.grade(self.rows,self.d,m.targets(self.rows,self.data))
        self.assertEqual(r["counts"]["bridge"],dict(correct=1,wrong=0,hold=1))
        self.assertEqual(r["counts"]["literal"],dict(correct=0,wrong=0,hold=2))
    def test_controls(self):
        self.assertTrue(all(m.controls(self.rows,self.d,b"x",self.data).values()))
    def test_duplicate_label(self):
        self.data[0]["choices"]["label"][0]="B"
        with self.assertRaises(ValueError):m.targets(self.rows,self.data)
    def test_invalid_target(self):
        with self.assertRaises(ValueError):m.grade(self.rows,self.d,{"a":"X","b":"C"})
