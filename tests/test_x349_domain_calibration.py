import unittest
from tools.x349_domain_calibration import cert_bound,group_stats
class TestDomainCalibration(unittest.TestCase):
    def test_group_not_row(self):
        rows=[dict(source="a",score=4,exact=True),dict(source="a",score=3,exact=False),dict(source="b",score=5,exact=True)]
        self.assertEqual(group_stats(rows,2),dict(clean_groups=1,released_groups=2,clean_fraction=.5))
        self.assertEqual(group_stats(rows,4),dict(clean_groups=2,released_groups=2,clean_fraction=1.))
        self.assertIsNone(group_stats(rows,None)["clean_fraction"])
    def test_exact_lower_bound(self):
        self.assertEqual(cert_bound(0,0),0)
        self.assertAlmostEqual(cert_bound(24,24),(.05/6)**(1/24),places=10)
        self.assertLess(cert_bound(23,24),cert_bound(24,24))
if __name__=="__main__":unittest.main()
