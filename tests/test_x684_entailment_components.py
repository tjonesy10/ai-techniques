import unittest
from tools.x684_entailment_components import assess,row_keys

def r(i,q,*ks): return i,q,frozenset((q,*ks))
def run(dev, train=(), prior=()):
    return assess({"dev":dev,"train":train,"test":[]},set(prior))

class Components(unittest.TestCase):
    def test_transitive(self):
        x=run([r("a","qa","x"),r("b","qb","x","y"),r("c","qc","y")])
        self.assertEqual((x["eligible_components"],x["eligible_rows"]),(1,3))
    def test_cross_split_propagation(self):
        x=run([r("a","qa","x"),r("b","qb","x","y")],[r("c","qc","y")])
        self.assertEqual(x["blocked_dev_rows"],2)
    def test_prior(self):
        self.assertEqual(run([r("a","qa","x"),r("b","qb","x")],prior=["qa"])["blocked_dev_rows"],2)
    def test_duplicate(self):
        self.assertEqual(run([r("a","qa","x"),r("a","qb","y"),r("b","qc","y")])["blocked_dev_rows"],3)
    def test_cross_field(self):
        self.assertEqual(run([r("a","qa","x"),r("b","x","y"),r("c","qc","z")])["eligible_components"],2)
    def test_invalid(self):
        for triples in ({}, {"int1":"a"}, {"sent1":None}):
            with self.assertRaises(ValueError): row_keys({"id":"a","question":"q","meta":{"triples":triples}})
