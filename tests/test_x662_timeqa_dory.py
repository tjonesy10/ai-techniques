import unittest
from tools.x662_timeqa_dory import rank,packets
class PacketTests(unittest.TestCase):
    def test_year_and_overlap(self):
        self.assertEqual(rank("Who lived here 1999?", "She lived here in 1999."),(3,1))
    def test_distinct_and_bound(self):
        p=packets("A 1999. B 1998. C 1999. D 1997. E 1995.","1999?",[3])
        self.assertEqual(p[0],((3,),"C 1999."))
        self.assertEqual(p[1][0],(1,))
        self.assertEqual(len({x[1] for x in p}),4)
    def test_no_overlapping_support(self):
        p=packets("A 1. B 2. C 3. D 4. E 5. F 6. G 7.","A?",[3,4])
        self.assertTrue(all(not set(i)&{3,4} for i,_ in p[1:]))
    def test_insufficient(self):
        with self.assertRaises(ValueError):packets("A. B. C.","A?",[1,2])
    def test_non_utf8_model_log(self):
        from tools.x662_timeqa_dory import precheck_counts
        self.assertEqual(precheck_counts(b"meta \xc4\nX333_PRECHECK\t1-0\t529\n"),{"1-0":529})
        with self.assertRaises(ValueError):
            precheck_counts(b"X333_PRECHECK\ta\t1\nX333_PRECHECK\ta\t2\n")
