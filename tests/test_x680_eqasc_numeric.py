import copy
import unittest
from tools import x679_eqasc_source as old, x680_eqasc_numeric as m

class NumericLabels(unittest.TestCase):
    def setUp(self):
        self.c = ["Q","A is B","B is C",list("ABCDEFGH")]
        self.row = {"question":{"stem":"Q","choices":[dict(label=str(i+1),text=x,chains=[]) for i,x in enumerate("ABCDEFGH")]},
                    "answerKey":"3","fact1":"A is B","fact2":"B is C"}
        self.row["question"]["choices"][2]["chains"] = [[{"text":"B is C"},{"text":"A is B"},{"turk_label":{"label":"unused"}}]]
    def test_exact_and_unchanged(self):
        before = copy.deepcopy(self.row)
        r = old.compare(m.adapt(self.row),self.c,"C")
        self.assertTrue(r["identity_exact"])
        self.assertEqual(r["exact_with_turk_metadata"],1)
        self.assertEqual(before,self.row)
        with self.assertRaises(ValueError): old.compare(self.row,self.c,"C")
    def test_duplicate(self):
        self.row["question"]["choices"][0]["label"]="2"
        with self.assertRaises(ValueError):m.adapt(self.row)
    def test_unknown_or_mixed(self):
        for k in ("A","9","01",""):
            self.row["question"]["choices"][0]["label"]=k
            with self.assertRaises(ValueError):m.adapt(self.row)
    def test_nonstring(self):
        for k in (1,True,None):
            self.row["question"]["choices"][0]["label"]=k
            with self.assertRaises(ValueError):m.adapt(self.row)
    def test_bad_answer_key(self):
        for k in ("9","A",3,True):
            self.row["answerKey"]=k
            with self.assertRaises(ValueError):m.adapt(self.row)
    def test_content_change_not_equivalence(self):
        self.row["fact2"]="other"
        self.row["question"]["choices"][2]["text"]="D"
        r=old.compare(m.adapt(self.row),self.c,"C")
        self.assertFalse(r["identity_exact"])
        self.assertFalse(r["answer_exact"])
        self.assertFalse(r["facts_exact"])
