import unittest
from src.logic_grounding import compile_rule_context,repair_final_query_header
from src.external_logic import solve,classification

class GroundingTest(unittest.TestCase):
    def answer(self,text):
        n,c,q=compile_rule_context(text)
        return classification(tuple(solve(n,c+((v,),))[0] for v in (-q,q)))

    def test_repair(self):
        n,c,q,old=repair_final_query_header("p cnf 1 2\n1 0\n-2 0")
        self.assertEqual((n,c,q,old),(2,((1,),),-2,1))
        with self.assertRaises(ValueError):
            repair_final_query_header("p cnf 1 2\n2 0\n-3 0")

    def test_relational_grounding(self):
        self.assertEqual(self.answer("The cat likes the cow. If someone likes the cow then they are nice $query$ The cat is nice."),"true")
        self.assertEqual(self.answer("The cat likes the cow. If someone likes the cow then they are nice $query$ The cow is nice."),"unknown")
        self.assertEqual(self.answer("All red people are not nice. Bob is red $query$ Bob is nice."),"false")

    def test_bare_and_negative(self):
        self.assertEqual(self.answer("Bob is big. Bob is not green. If someone is big and not green then they are cold $query$ Bob is cold."),"true")
