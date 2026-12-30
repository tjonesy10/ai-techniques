import unittest
import numpy as np
from tools.x528_regex_semantic import compile_regex
from tools.x531_regex_recurrent_bank import (minimize, table, quotient, weights, audit_weights,
    indexed, recurrent, scalar, encode, equal, evaluate)

class RecurrentRegexTests(unittest.TestCase):
    def family(self):
        return [(p,d,minimize(d)) for p in ('a*b','[ab]+','c?')
                for d in (compile_regex(p),)]

    def test_all_prefixes(self):
        family=self.family()
        words=['','a','ab','a'*128+'b','!','c']
        ref=scalar(family,words)
        self.assertEqual(ref[2],0)
        t,f=table(family); qt,m,err=quotient(t)
        self.assertEqual(err,0)
        self.assertLess(qt.shape[1],t.shape[1])
        e=encode(words)
        self.assertTrue(equal(ref,indexed(t,f,e)))
        for dtype in (np.float16,np.float32):
            for tr,s in ((t,e),(qt,m[e])):
                w=weights(tr,dtype)
                self.assertEqual(audit_weights(w,tr),0)
                ans=recurrent(w,f,s)
                self.assertTrue(equal(ref,ans))
                self.assertEqual(ans[2],0)

    def test_bank_replay_and_mutants(self):
        banks=[((1,0),self.family()),((2,1),self.family()[::-1])]
        m,a,d=evaluate(banks)
        m2,a2,d2=evaluate(banks,True)
        self.assertEqual(a,a2);self.assertEqual(d,d2)
        for k in ('weight','verdict','trace'):
            self.assertGreater(a[k+'_mutants'],0)
            self.assertEqual(a[k+'_mutants'],a[k+'_detected'])
        self.assertLess(m['quotient32']['bytes'],m['full32']['bytes'])

if __name__=='__main__':unittest.main()
