import unittest
from runtime.wsp_relational import parse,parse_atom,compile_sparse,run_sparse
from runtime.wsp_horn import direct,compile_rules,run,label
import numpy as np

class RelationalTests(unittest.TestCase):
    def test_binding_and_ellipsis(self):
        a,f,r,q=parse('The bald eagle is young. The bald eagle is cold. The tiger likes the bald eagle. If someone is young and cold then they chase the tiger. If someone chases the tiger and the tiger likes the bald eagle then they are red.', ['The bald eagle is red.','The tiger is red.','The tiger does not like the bald eagle.'])
        expected=['True','Unknown','False']
        trace=direct(f,r)
        self.assertEqual([label(trace[-1],x) for x in q],expected)
        for typ in [np.float16,np.float32]:
            self.assertTrue(np.array_equal(run(compile_rules(a,r,typ),a,f),[[x in st for x in a] for st in trace]))
            self.assertTrue(np.array_equal(run_sparse(compile_sparse(a,r,typ),a,f),[[x in st for x in a] for st in trace]))
    def test_constant_head_and_negative(self):
        a,f,r,q=parse('The mouse does not like the tiger. If someone does not like the tiger then the tiger is kind.', ['The tiger is kind.','The mouse likes the tiger.'])
        self.assertEqual([label(direct(f,r)[-1],x) for x in q],['True','False'])
    def test_unsupported(self):
        for s in ['The tiger maybe likes the cat','Someone likes the tiger','The tiger sees something','The tiger is probably blue']:
            with self.assertRaises(ValueError):parse_atom(s)
        with self.assertRaises(ValueError):parse('The tiger is kind. If the tiger is kind then they are big.', ['The tiger is big.'])
