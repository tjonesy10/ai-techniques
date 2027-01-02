import unittest
from tools.x686_entailment_proof import dot,lisp,match,controls

class ProofTests(unittest.TestCase):
    def setUp(self):
        self.params=("sent1 & sent2 -> int1: C; int1 & sent3 -> hypothesis;",{"sent1":"A","sent2":"B","sent3":"D"},"E","((((sent1 sent2) -> int1) sent3) -> int2)","int2",{"int1":"C","int2":"E"})
    def test_exact(self):
        self.assertTrue(match(*self.params))
    def test_controls(self):
        self.assertEqual(controls(*self.params),(6,1))
    def test_altered_text(self):
        p,l,t,tree,r,ints=self.params
        self.assertFalse(match(p.replace(": C",": X"),l,t,tree,r,ints))
    def test_shape(self):
        p,l,t,tree,r,ints=self.params
        with self.assertRaises(ValueError):
            dot(p.replace("sent1","sent9"),l,t)
    def test_tree_error(self):
        p,l,t,tree,r,ints=self.params
        with self.assertRaises(ValueError):
            lisp(tree+")",l,r)
    def test_roottext(self):
        p,l,t,tree,r,ints=self.params
        with self.assertRaises(ValueError):
            dot(p.replace("hypothesis;","hypothesis: wrong;"),l,t)
    def test_single_step(self):
        self.assertTrue(match("sent1 -> hypothesis;",{"sent1":"A"},"B","((sent1) -> int1)","int1",{"int1":"B"}))
