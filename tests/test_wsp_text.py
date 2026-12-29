import unittest
import numpy as np
from runtime.wsp_text import compile_program,core,encode,forward
from tools.audit_x479_pbe import interpret

class TextProgramTests(unittest.TestCase):
    def check(self,p,rows):
        for dtype in (np.float32,np.float16):
            actual,states=forward(core(dtype),compile_program(p,dtype),*encode(rows))
            self.assertEqual(actual,[interpret(p,x) if p is not None and all(s.isascii() for s in x) else None for x in rows])
    def test_program(self):
        p=[("slice",0,("digits",0,0),("digits",-1,1),"id"),("lit",":"),("slice",1,("letters",-1,0),("letters",-1,1),"upper")]
        self.check(p,[("aa12--345","x abc"),("","ab"),("12","z"),("7",),("x"*127+"0","a")])
    def test_absolute(self):
        self.check([("slice",0,("abs",0,0),("abs",-1,0),"lower")],[("A\x00B",),("",),("AZ"*64,),("é",)])
    def test_reverse_absent(self):
        self.check([("slice",0,("letters",-4,1),("digits",0,0),"id")],[("a1b2c3d4",),("a1",),("123",),("1a2b3c4d",)])
    def test_empty(self):
        self.check([], [("",),("ABC",)])
        self.check(None,[("",),("ABC",)])
    def test_mutations(self):
        p=[("slice",0,("digits",0,0),("digits",0,1),"id")]
        for dtype in (np.float32,np.float16):
            b=compile_program(p,dtype)
            row=[("x12--34",)]
            self.assertEqual(forward(core(dtype),b,*encode(row))[0],["12"])
            b.index[0,1]=1
            self.assertEqual(forward(core(dtype),b,*encode(row))[0],["12--34"])
    def test_whitespace(self):
        self.check([("slice",0,("nonspace",0,0),("nonspace",-1,1),"id")],[("\x1c a\tB \x1d",),("\t",)])
