import unittest
from tools.x635_async_effect_fence import valid_status,control_count,expected
class TestStatus(unittest.TestCase):
    def test_terminal_identity(self):
        self.assertTrue(valid_status(["first","x",0,7,"pending",None],"first","x",0,7))
        self.assertTrue(valid_status(["first","x",0,7,"aborted",None],"first","x",0,7))
        self.assertTrue(valid_status(["first","x",0,7,"committed",1],"first","x",0,7))
        self.assertFalse(valid_status(["first","x",0,7,"pending",1],"first","x",0,7))
        self.assertEqual(control_count(),8)
    def test_oracle(self):
        self.assertEqual(expected("absence","late_commit"),("released",2,0,2))
        self.assertEqual(expected("terminal","revoked"),("held_authority",1,1,1))
        self.assertEqual(expected("fenced","revoked"),("held_authority",0,0,1))
