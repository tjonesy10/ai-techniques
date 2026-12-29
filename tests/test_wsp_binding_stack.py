import unittest
import numpy as np
from runtime.wsp_binding_stack import *
from tools.audit_x477_binding_stack import oracle

class BindingStackTests(unittest.TestCase):
    def test_inherited_parent_and_restore(self):
        tape=[[PUSH,1,1,3],[INHERIT,2,2,0],[THEME,0,0,4],[POP,0,0,0],[RECIPIENT,0,0,5],[POP,0,0,0]]
        self.assertTrue(admissible(tape,4,8,3))
        w=compile_stack(4,8,3,np.float32)
        token=encode([tape],w)
        s=initial(1,w)
        result=[]
        for j in range(len(tape)):
            s,out=step(w,s,tuple(x[:,j] for x in token))
            result.append([int(np.argmax(a[0]))+1 if a[0].sum() else 0 for a in out])
        self.assertEqual(result,[r[2] for r in oracle(tape,4,8,3)])
        self.assertEqual(s[0][0,0],1)
        self.assertEqual(s[1].sum(),0)
    def test_reject_malformed(self):
        for t in ([[INHERIT,1,1,0],[POP,0,0,0]],[[PUSH,1,1,1]],[[POP,0,0,0]]):
            self.assertFalse(admissible(t,4,8,3))
            self.assertIsNone(oracle(t,4,8,3))
