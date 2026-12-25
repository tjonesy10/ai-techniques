import unittest
from tools.resource_comparisons import row
class ResourceComparisonsTest(unittest.TestCase):
    def test_zero_accepted_undefined(self):
        x=row({"id":"r"},"scope","a","b",0,0,5,"elapsed","seconds",2,1,"labels","partial")
        self.assertIsNone(x["baseline_per_accepted"]);self.assertIsNone(x["candidate_per_accepted"])
        self.assertFalse(x["axis_count_dominance"]);self.assertIsNone(x["full_cost_dominance"])
    def test_lower_cost_lower_quality_is_not_dominance(self):
        x=row({"id":"r"},"scope","a","b",5,4,5,"elapsed","seconds",2,1,"labels","partial")
        self.assertFalse(x["quality_count_noninferior"]);self.assertFalse(x["axis_count_dominance"])
    def test_higher_cost_more_success_per_success(self):
        x=row({"id":"r"},"scope","a","b",2,4,5,"elapsed","seconds",2,3,"labels","partial")
        self.assertLess(x["candidate_per_accepted"],x["baseline_per_accepted"]);self.assertFalse(x["axis_count_dominance"])
        self.assertIsNone(x["direct_usd"]);self.assertIsNone(x["energy_j"])
    def test_invalid_counts(self):
        with self.assertRaises(AssertionError):row({"id":"r"},"scope","a","b",6,4,5,"elapsed","seconds",2,1,"labels","partial")
if __name__=="__main__":unittest.main()
