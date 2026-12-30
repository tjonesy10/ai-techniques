import itertools
import re
import unittest
from tools.x528_regex_semantic import compile_regex, accepts, signature, witness, Unsupported


class TestRegexSemantic(unittest.TestCase):
    def test_reference(self):
        for p in ('a|b', '[ab]', 'a{0,3}b', '(ab|a)*', '[^ab]', 'a+?', '(a?)*b'):
            d = compile_regex(p) if '^' not in p else None
            if d is None:
                continue
            for n in range(5):
                for chars in itertools.product('ab ', repeat=n):
                    s = ''.join(chars)
                    self.assertEqual(accepts(d,s), bool(re.fullmatch(p,s)), (p,s))

    def test_equivalence_and_witness(self):
        a,b = compile_regex('(a|b)*'),compile_regex('[ab]*')
        self.assertEqual(signature(a),signature(b))
        self.assertIsNone(witness(a,b))
        self.assertEqual(witness(compile_regex('a{2}'),compile_regex('a{3}')), 'aa')

    def test_reject(self):
        for p in (r'(a)\1','a*+','a{21}','(?=a)a','^a'):
            with self.assertRaises(Unsupported):
                compile_regex(p)
