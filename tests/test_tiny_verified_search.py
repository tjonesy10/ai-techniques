"""Independent evaluator controls for finite-domain semantics, no model dependency."""
import unittest
from tools.tiny_verified_search_audit import execute,SIGNATURE,first,pick,PROGRAMS,D

class CheckedSearchContract(unittest.TestCase):
    def test_composition_order(self):
        self.assertEqual(execute('GH',(-2,0,1)),(-2,2,4))
        self.assertEqual(execute('HG',(-2,0,1)),(-3,1,3))
        self.assertEqual(len(D),125)
        self.assertEqual(len(PROGRAMS),64)
        self.assertEqual(SIGNATURE['AA'],SIGNATURE['CD'])
    def test_public_check_not_semantic_equivalence(self):
        public=[(0,1,2),(1,1,2)]
        self.assertTrue(all(execute('FF',x)==execute('AA',x) for x in public))
        self.assertNotEqual(SIGNATURE['FF'],SIGNATURE['AA'])
    def test_selection_and_draw(self):
        self.assertEqual(first(['AA','BB','CC'],{'BB'}),('BB',2))
        self.assertEqual(first(['AA','BB','CC'],{'BB'},True),('BB',3))
        self.assertEqual(first(['AA','BB'],set()),(None,2))
        self.assertEqual(pick([0.0]*8,0.0),'A')
        self.assertEqual(pick([0.0]*8,0.99999),'H')
if __name__=='__main__':unittest.main()
