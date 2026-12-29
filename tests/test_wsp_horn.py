import unittest
import numpy as np
from runtime.wsp_horn import parse,direct,compile_rules,run,label
class HornTests(unittest.TestCase):
    def test_explicit_negative_and_unknown(self):
        a,f,r,q=parse('Ada is blue. All blue people are not red. If someone is not red then they are kind.',['Ada is red.','Ada is kind.','Ada is quiet.'])
        ref=direct(f,r)
        self.assertEqual([label(ref[-1],x) for x in q],['False','True','Unknown'])
        for dtype in (np.float32,np.float16):
            np.testing.assert_array_equal(run(compile_rules(a,r,dtype),a,f),[[x in s for x in a] for s in ref])
    def test_ground_and_conflict(self):
        a,f,r,q=parse('Ada is blue. Bob is red. If Ada is blue and Bob is red then Ada is not blue.',['Ada is blue.'])
        self.assertEqual(label(direct(f,r)[-1],q[0]),'Conflict')
    def test_unsupported(self):
        with self.assertRaises(ValueError):parse('Ada likes Bob.',['Ada is blue.'])
if __name__=='__main__':unittest.main()
