import unittest
from fractions import Fraction
from tools.x538_turn_evidence import parents, all_candidates, direct, run


class TurnEvidenceTests(unittest.TestCase):
    def fixture(self, gold):
        return dict(table=[["Name","Value"],["A","5"],["B","5"]],
                    pre_text=["There were 5 items."],post_text=["5 and 5."],
                    annotation={"gold_ind":gold,"cur_program":"5"})

    def test_parent_filter_same_value_different_sources(self):
        row=self.fixture({"table_2":"","text_1":""})
        support=parents(row)
        self.assertEqual(support,{("table",2),("post_text",0)})
        full=all_candidates(row)[Fraction(5)]
        result=direct(row,support)[Fraction(5)]
        self.assertEqual(len(full),5)
        self.assertEqual(result,{("table",2,1,0),("post_text",0,0,1),("post_text",0,6,7)})
        self.assertEqual(result,{a for a in full if a[:2] in support})

    def test_bad_keys_hold(self):
        for bad in ("table_3","table_01","text_2","other_0","text_-1"):
            self.assertIsNone(parents(self.fixture({bad:""})))
        self.assertIsNone(parents(self.fixture([])))
        self.assertEqual(parents(self.fixture({})),set())

    def test_unique_resolution_and_missing_support(self):
        rows=[self.fixture({"table_1":""}),self.fixture({})]
        a=run(rows);b=run(rows,True)
        self.assertEqual(a["digest"],b["digest"])
        self.assertEqual(a["counts"],b["counts"])
        self.assertEqual(a["counts"]["multiple_to_one"],1)
        self.assertEqual(a["counts"]["multiple_to_zero"],1)
