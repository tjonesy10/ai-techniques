import unittest
import numpy as np
from runtime.wsp_sequence import Program, compile_program, rollout


class RecurrentSequenceTests(unittest.TestCase):
    def test_independent_programs_and_eos(self):
        p = Program(((0,1),(1,0)),0,4)
        w = compile_program(p)
        t,_ = rollout(w,0,(1,1,0,1),10)
        self.assertEqual(np.argmax(t[:5,:2],axis=1).tolist(),[0,1,0,0,1])
        self.assertEqual(t[:,-1].tolist(),[0]*5+[1]*6)
        self.assertTrue(np.all(t[5:]==t[5]))
        other=compile_program(Program(((1,0),(0,1)),0,4))
        self.assertNotEqual(w.digest(),other.digest())
        self.assertEqual(w.digest(),compile_program(p).digest())

    def test_bounds_and_initially_empty(self):
        w=compile_program(Program(((0,1),(1,0)),0,1),np.float16)
        with self.assertRaises(ValueError):
            rollout(w,0,(True,),1)
        with self.assertRaises(ValueError):
            rollout(w,0,(1,),5)
        t,_=rollout(w,0,(),4)
        self.assertEqual(t[:,-1].tolist(),[0,1,1,1,1])
        self.assertTrue(np.all(t[1:]==t[1]))
