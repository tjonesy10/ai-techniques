import unittest
from src.external_logic import cheap,solve,compile_single_entity,classification,dimacs

class ExternalLogicTest(unittest.TestCase):
    def test_needs_search(self):
        # Unsatisfiable 2-variable formula without unit clause.
        c=((1,2),(1,-2),(-1,2),(-1,-2))
        self.assertIsNone(cheap(2,c)[0])
        self.assertEqual(solve(2,c)[:2],(False,None))

    def test_singleton_parser(self):
        n,c,q=compile_single_entity("The dog is red. If the dog is red then the dog is big $query$ The dog is not big.")
        pair=tuple(solve(n,c+((l,),))[0] for l in (-q,q))
        self.assertEqual(classification(pair),"false")
        with self.assertRaises(ValueError):
            compile_single_entity("The bear is red $query$ The dog is red.")

    def test_strict_dimacs(self):
        self.assertEqual(dimacs("p cnf 2 2\n1 2 0\n-2 0"),(2,((1,2),),-2))
        with self.assertRaises(ValueError):
            dimacs("p cnf 2 2\n1 2 0\n-3 0")
