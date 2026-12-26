import unittest
from tools.x218_prepare import para,conflict
class VariantTest(unittest.TestCase):
    def test_revision_conflict_not_epoch(self):
        e={'family':'payment_cleanup','kind':'fact_received','subject':'bank_check','revision':1,'epoch':1}
        self.assertEqual(para(e),'We have obtained version 1 of the bank check. Review cycle 1.')
        self.assertEqual(conflict(e,'Bank check revision 1 was received. Review round 1.'),'Bank check revision 2 was received. Review round 1.')
