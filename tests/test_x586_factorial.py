import unittest
from pathlib import Path
from tools import x586_factorial as x
from tools import x586_factorial_verify as v
class TestX586(unittest.TestCase):
    def setUp(self):
        self.source,self.digest=x.load(Path(__file__).resolve().parents[1]/"runs/X586-dev-001/ceramic.csv")
    def test_query_compilation(self):
        qs=list(x.queries());self.assertEqual(len(qs),191)
        for q in qs:self.assertEqual(x.weights(q),v.support(self.source,q))
    def test_mutations(self):self.assertEqual(x.controls(self.source,self.digest),[True]*8)
    def test_missing(self):
        q=next(x.queries());allowed=set(self.source)-{0}
        self.assertIsNone(x.candidate(self.source,q,allowed,self.digest,1))
        self.assertTrue(v.accept(self.source,q,allowed,1,self.digest,None))
