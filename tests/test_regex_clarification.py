import unittest
from tools.x530_regex_clarification import controls, prepare, episode
from tools.x528_regex_semantic import compile_regex, accepts, signature

class RegexClarificationTests(unittest.TestCase):
    def test_controls(self):
        self.assertTrue(all(controls()))

    def test_gold_present(self):
        f,p,*_=prepare([(0,0,'a'),(1,0,'b'),(2,0,'c'),(3,0,'d')])
        for mode in ('first','balanced'):
            ids,h,bad,replay=episode(f,p,lambda x:x=='d',mode)
            self.assertEqual(ids,(3,))
            self.assertLessEqual(len(h),4)
            self.assertEqual((bad,replay),(0,0))

    def test_wrong_singleton_is_possible(self):
        f,p,*_=prepare([(0,0,'a'),(1,0,'b')])
        ref=compile_regex('c')
        ids,_,_,_=episode(f,p,lambda x:accepts(ref,x),'balanced')
        self.assertEqual(len(ids),1)
        self.assertNotEqual(f[ids[0]][2], signature(ref))
