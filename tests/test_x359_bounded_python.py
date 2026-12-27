import unittest
from tools.x359_bounded_python import *
class Interpreter(unittest.TestCase):
    def test_arithmetic(self):
        self.assertEqual(interpret('def f(x):\n    y = x + 2\n    return y * 3','4')[:2],(True,18))
    def test_loop(self):
        self.assertEqual(interpret('def f(xs):\n    z=[]\n    for x in xs:\n        z.append(x+1)\n    return z','[1,2]')[:2],(True,[2,3]))
    def test_no_exec(self):
        for code in ['def f(x):\n    return open(x)','def f(x):\n    return x.__class__','def f(x):\n    import os\n    return 1','def f(x):\n    return f(x)','def f(x):\n    while x:\n        x-=1\n    return x']:
            self.assertFalse(admission(code))
    def test_bounds(self):
        for code,inp in [('def f(x):\n    return x*100000','"a"'),('def f(x):\n    return range(x)','10000'),('def f(x):\n    return 2 ** x','1000')]:
            self.assertFalse(interpret(code,inp)[0])
    def test_literal(self):
        self.assertEqual(inputs('1, [2]'),[1,[2]])
        self.assertFalse(strict_eq([True],[1]))
        with self.assertRaises((ValueError,Unsupported)):literal('open("x")')
