"""Deterministic regression tests for X473's finite-state arithmetic contract."""
import unittest
import numpy as np
from tools.x473_stable_snap import block,controls,exact,solve
from tools.x471_compact_address import signed,check_codes,read

class StableSnapTests(unittest.TestCase):
    def test_thresholds_and_collision(self):
        c=controls()
        self.assertTrue(all(x['exact'] for x in c['endpoints'].values()))
        self.assertTrue(c['collision_rejected'])
        self.assertTrue(c['invalid_signed'])
    def test_non_power_of_two_addresses(self):
        for dtype in (np.float16,np.float32):
            k=signed(11,4,dtype)
            check_codes(k)
            f=np.arange(11)[::-1]
            h,m,_=block(k,k,k[f],np.eye(4,dtype=dtype),3,'signed')
            self.assertTrue(np.array_equal(read(h,'signed'),f))
            self.assertGreaterEqual(m,.5)
    def test_full_panels_match_integer(self):
        f=[1,2,3,4,0,4,5,6,8,6,9]
        q=[0,3,10]
        for mode in ('frozen','hybrid','refresh'):
            a=exact(f,q,mode,False);b=exact(f,q,mode,True)
            self.assertEqual(a,b)
            for variant in ('bits32-full','bits32-tile','bits16-tile'):
                r=solve(f,q,mode,variant)
                self.assertEqual((r['trace'],r['banks']),a)
if __name__=='__main__':unittest.main()
