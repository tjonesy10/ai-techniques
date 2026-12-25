import unittest
from runtime.map_investment import Investment
class TestInvestment(unittest.TestCase):
    def test_only_completed_observations(self):
        p=Investment(128,100)
        for _ in range(7):p.observe(100,10)
        self.assertFalse(p.should_invest())
        p.observe(100,10);self.assertTrue(p.should_invest());p.invest()
        self.assertFalse(p.should_invest())
    def test_low_overhead(self):
        p=Investment(16,100)
        for _ in range(8):p.observe(10,10)
        self.assertFalse(p.should_invest())
        with self.assertRaises(ValueError):p.invest()
    def test_reject_bad(self):
        p=Investment(16,100)
        with self.assertRaises(ValueError):p.observe(2,3)
if __name__=="__main__":unittest.main()
