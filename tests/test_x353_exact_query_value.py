import unittest
from tools.x353_exact_query_value import project, terminal, grouped, evaluate, audit_receipt
class TestQueryValue(unittest.TestCase):
    def test_cost_asymmetric(self):
        self.assertEqual(terminal(.6,3,1)[1],"reject")
        self.assertEqual(terminal(.6,1,3)[1],"accept")
    def test_grouped_probability(self):
        a={(0,0):(.3,.1),(0,1):(.7,.9)}
        m,p=grouped(a,(1,))[(0,None)]
        self.assertAlmostEqual(m,1)
        self.assertAlmostEqual(p,.66)
    def test_query_projection(self):
        self.assertEqual(project((0,1,2,0),(1,3)),(0,None,2,None))
    def test_audit_corrupt(self):
        row={"cost":.01,"losses":[1,1],"policies":{"adaptive":{"loss":.2,"queries":.3,"total":.203}}}
        expected={"cost":.01,"losses":[1,1],"audit":{"loss":.2,"queries":.3,"total":.203}}
        self.assertTrue(audit_receipt([row],[expected]))
        row["policies"]["adaptive"]["total"]+=.01
        with self.assertRaises(AssertionError):audit_receipt([row],[expected])
