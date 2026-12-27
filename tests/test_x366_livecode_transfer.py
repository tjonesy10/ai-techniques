import unittest
from tools.x366_livecode_transfer import normalize,independent_binding,outcome

class StrictFormatTests(unittest.TestCase):
    def test_binds_named_literals_in_declared_order(self):
        code='from typing import List\ndef add(a: int, xs: List[int]) -> int:\n return a+sum(xs)\n'
        nc,ni,why=normalize(code,'xs=[2,3], a=4','add')
        self.assertEqual(why,'adapted')
        independent_binding(code,'xs=[2,3], a=4','add',nc,ni)
        self.assertTrue(outcome(nc,ni,'9')['correct'])
    def test_rejects_bad_bindings(self):
        code='def add(a, xs): return a+sum(xs)'
        for args in ('a=4','a=4, a=2, xs=[1]','a=4, xs=__import__("os")','4, xs=[2,3]'):
            self.assertIsNone(normalize(code,args,'add')[0])
    def test_rejects_executable_annotation(self):
        self.assertIsNone(normalize('def f(x: evil()): return x','x=1','f')[0])
    def test_original_fragment_adapter_rejects_complete_call(self):
        self.assertEqual(normalize('def f(x:int): return x','f(x=1)','f')[2],'positional_argument')

if __name__=='__main__':unittest.main()
