import unittest
from runtime.wsp_factored import Atom,Rule,compile_plan,tensor_trace,indexed_trace
from tools.x466_wsp_factored import fixture
from tools.audit_x466_wsp_factored import sql_trace

class TestFactored(unittest.TestCase):
    def test_dev(self):
        for n in (2,3,5):
            s,r,f=fixture(n,.2,17+n)
            a=tensor_trace(n,s,compile_plan(n,s,r),f)
            self.assertEqual(a,indexed_trace(n,s,r,f))
            self.assertEqual(a,sql_trace(n,s,r,f))
    def test_range_restriction(self):
        with self.assertRaises(ValueError):
            compile_plan(2,{'a':1},[Rule((Atom('a',('x',)),),Atom('a',('y',)))])
    def test_constant_and_repeat(self):
        s={'a':2,'b':1}
        r=[Rule((Atom('a',('x','x')),),Atom('b',('x',)))]
        f={('a',(0,1)),('a',(1,1))}
        self.assertEqual(tensor_trace(2,s,compile_plan(2,s,r),f),sql_trace(2,s,r,f))
