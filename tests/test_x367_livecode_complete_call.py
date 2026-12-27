import unittest
from tools.x367_livecode_complete_call import normalize, independent_binding, outcome

class CompleteCallTests(unittest.TestCase):
    def test_exact_declared_callee(self):
        src='def add(a: int, b: int) -> int: return a+b'
        c,i,why=normalize(src,'add(b=4,a=5)','add')
        self.assertEqual(why,'adapted')
        independent_binding(src,'add(b=4,a=5)','add',c,i)
        self.assertTrue(outcome(c,i,'9')['correct'])
        for call in ('wrong(b=4,a=5)','obj.add(a=5,b=4)','add(5,b=4)','add(a=5,a=4)','add(**{"a":5,"b":4})','add(a=5,b=eval("4"))'):
            self.assertIsNone(normalize(src,call,'add')[0])

if __name__=='__main__':unittest.main()
