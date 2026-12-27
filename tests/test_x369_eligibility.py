import datetime as dt
import unittest
from dataclasses import replace
from tools.x369_eligibility import State,produce,revalidate,solve,NOW
from tools.x369_eligibility_audit import corruptions

class Eligibility(unittest.TestCase):
    def setUp(self):
        self.state=State("business",NOW-dt.timedelta(days=2),False,0,("available","delayed"),"plan")
    def test_transfer_overrides_positive(self):
        s=replace(self.state,statuses=("flying","available"))
        cert,_=produce("scope",s)
        self.assertEqual(cert["decision"],"TRANSFER")
        self.assertTrue(revalidate(cert,"scope",s)[0])
        self.assertFalse(revalidate(cert,"scope",self.state)[0])
    def test_unrelated_mutation_reuses(self):
        cert,_=produce("scope",self.state)
        self.assertEqual(cert["decision"],"ELIGIBLE")
        self.assertTrue(revalidate(cert,"scope",replace(self.state,baggage=3))[0])
        self.assertFalse(revalidate(cert,"bad",self.state)[0])
    def test_deny_and_rebuild(self):
        a=replace(self.state,cabin="economy")
        b=replace(a,insured=True,reason="health")
        rows=list(solve("scope",[a,b],"certificate"))
        self.assertEqual([r["decision"] for r in rows],["INELIGIBLE","ELIGIBLE"])
        self.assertTrue(rows[1]["rebuild"])
    def test_corruption(self):self.assertEqual(len(corruptions()),8)
