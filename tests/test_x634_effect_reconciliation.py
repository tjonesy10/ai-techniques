import unittest
from tools.x634_effect_reconciliation import valid_receipt, expectation
class TestReceipt(unittest.TestCase):
    def test_exact_identity(self):
        self.assertTrue(valid_receipt([1,"a",0,12],"a",0,12))
        self.assertFalse(valid_receipt([1,"a",1,12],"a",0,12))
        self.assertFalse(valid_receipt([1,"b",0,12],"a",0,12))
        self.assertFalse(valid_receipt([True,"a",0,12],"a",0,12))
    def test_oracle(self):
        self.assertEqual(expectation("blind","guard","loss_after"),("held_unknown",1,1))
        self.assertEqual(expectation("blind","retry","loss_after"),("released",2,2))
        self.assertEqual(expectation("readback","guard","loss_after"),("released",1,1))
