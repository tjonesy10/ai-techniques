import copy
import unittest
from tools import x679_eqasc_source as m
class TestSource(unittest.TestCase):
    def setUp(self):
        self.c=["Q","A is B","B is C",list("ABCDEFGH")]
        self.r={"id":"a","question":{"stem":"Q","choices":[dict(label=x,text=x,chains=[]) for x in "ABCDEFGH"]},"answerKey":"C","fact1":"A is B","fact2":"B is C"}
        self.r["question"]["choices"][2]["chains"]=[[{"text":"B is C"},{"text":"A is B"},{"turk_label":{"label":"never inspect"}}]]
    def test_matching(self):
        result=m.compare(self.r,self.c,"C")
        self.assertTrue(result["identity_exact"]);self.assertEqual(result["exact_with_turk_metadata"],1)
    def test_roster(self):
        for data,ids in (([self.r,self.r],{"a","b"}),([self.r],{"b"}),([],{"a"})):
            with self.assertRaises(ValueError):m.roster(data,ids)
    def test_corrupt_choices(self):
        r=copy.deepcopy(self.r);r["question"]["choices"][0]["label"]="B"
        with self.assertRaises(ValueError):m.compare(r,self.c,"C")
    def test_wrong_facts_and_target(self):
        r=copy.deepcopy(self.r);r["fact2"]="X"
        self.assertFalse(m.compare(r,self.c,"D")["identity_exact"])
        self.assertFalse(m.compare(r,self.c,"D")["answer_exact"])
    def test_normalized_not_exact(self):
        r=copy.deepcopy(self.r);r["question"]["stem"]="q!"
        result=m.compare(r,self.c,"C")
        self.assertFalse(result["identity_exact"]);self.assertTrue(result["identity_norm"])
    def test_shape(self):
        r=copy.deepcopy(self.r);r["question"]["choices"][2]["chains"]=[[]]
        with self.assertRaises(ValueError):m.compare(r,self.c,"C")
