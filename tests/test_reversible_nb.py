import unittest
from tests.optional_deps import require

require("numpy", "scipy", "sklearn")
import numpy as np
from src.reversible_nb import ReversibleNB
from src.sparse_nb import SparseNB

class ReversibleTests(unittest.TestCase):
    def test_correct_and_withdraw(self):
        m=ReversibleNB(["red","red","blue","green"],["x","x","y","y"],"s")
        self.assertEqual(m.apply("op","s","0",0,"y"),"applied")
        self.assertEqual(m.apply("withdraw","s","0",1,None),"applied")
        ref=SparseNB();ref.update(["red","blue","green"],["x","y","y"])
        self.assertTrue(np.array_equal(m.model.counts.toarray(),ref.counts.toarray()))
        self.assertTrue(np.array_equal(m.model.docs,ref.docs))
        prev=m.checkpoint()
        self.assertEqual(m.apply("op","s","0",0,"y"),"retry")
        self.assertEqual(m.apply("withdraw","s","0",1,None),"retry")
        for req in [("op","s","0",0,None),("other","s","0",2,"x"),
                    ("wrong","bad","1",0,"y"),("last","s","1",0,None),
                    ("new","s","2",0,"unknown"),("missing","s","9",0,None)]:
            with self.assertRaises(ValueError):m.apply(*req)
        self.assertEqual(m.checkpoint(),prev)
