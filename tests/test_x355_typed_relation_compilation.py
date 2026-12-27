import unittest
from tools.x355_typed_relation_compilation import compose,jaccard,jaccard_audit,prob,scores
class TestTypedCompose(unittest.TestCase):
    def test_complement(self):
        self.assertAlmostEqual(compose("negation_wrapper",[.2],"not"),.8)
    def test_joint_is_not_independence_proof(self):
        a=compose("compound_negation",[.8,.6],"and")
        self.assertAlmostEqual(a,.48)
        self.assertAlmostEqual(compose("compound_negation",[.8,.6],"nand"),1-a)
    def test_jaccard_parity(self):
        self.assertEqual(jaccard({"a","b"},{"a","c"}),jaccard_audit({"a","b"},{"a","c"}))
    def test_coherent_wrong(self):
        self.assertEqual(scores([{"typed":.9,"gold":False}],"typed")["correct"],0)
