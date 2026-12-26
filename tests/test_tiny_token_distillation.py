import unittest
from tools.tiny_token_distillation_audit import fixtures,pick,logits_ok

class TokenDistillationContract(unittest.TestCase):
    def test_disjoint_compositions(self):
        f=fixtures()
        self.assertEqual(len(f['support']),80)
        self.assertEqual(len(f['test']),72)
        self.assertEqual(len({x[1] for x in f['support']}),40)
        self.assertEqual(len({x[1] for x in f['test']}),24)
        self.assertFalse({x[1] for x in f['support']}&{x[1] for x in f['test']})
    def test_restricted_stop(self):
        self.assertTrue(logits_ok([0.0]*8,0))
        self.assertTrue(logits_ok([0.0]*9,2))
        self.assertFalse(logits_ok([0.0]*9,1))
        self.assertFalse(logits_ok([0.0]*8,2))
        self.assertEqual(pick([0.0]*8,.99999),'H')
        self.assertEqual(pick([0.0]*9,.99999),'S')
if __name__=='__main__':unittest.main()
