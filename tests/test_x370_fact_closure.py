import unittest
from tools.x370_fact_closure import Graph,parse
from tools.x370_fact_audit import extract,anchor,reach
class FactClosure(unittest.TestCase):
    def test_current_relation_redirects(self):
        g=Graph("Here is a list of facts:\n0. Example is married to Person A.\n1. Person A is a citizen of Country A.\n2. Person B is a citizen of Country B.\n3. Example is married to Person B.")
        result=g.compile("What is the country of citizenship of the spouse of Example?")
        self.assertEqual(result["packets"]["current"]["positions"],[2,3])
        self.assertEqual(result["packets"]["refresh"]["positions"],[1,3])
        self.assertEqual(result["packets"]["stale"]["positions"],[0,1])
        self.assertTrue(result["key_changed"])
    def test_maximal_anchor_and_missing(self):
        text="Here is a list of facts:\n0. John is married to A.\n1. John Smith is married to B."
        g=Graph(text)
        self.assertEqual(g.anchors("Who is John Smith married to?"),["john smith"])
        self.assertEqual(g.anchors("Who is someone else married to?"),[])
        r,e,f,l,b=extract(text)
        self.assertEqual(reach(anchor("Who is John Smith married to?",b),e,l),{1})
    def test_ambiguous_parser_abstains(self):
        self.assertIsNone(parse("0. A is married to B is married to C."))
        self.assertIsNone(parse("0. Unrecognized relation."))
