"""Regression controls from pinned PR2 publication audit."""
import unittest
from tools.evidence import grade_finding
from tools.build_frontier import dominates, mark_frontier

class EvidenceGuardTests(unittest.TestCase):
    def setUp(self):
        self.e={"status":"heldout_completed"}
        self.r={"id":"r", "status":"completed","split":"externally_authored_fixed_test","verification":"independently recounted","seeds":[42],"uncertainty":"one split"}
    def test_controls(self):
        e,r=self.e,self.r
        cases=[
          (e,r,None,"B"),
          (e,{**r,"seeds":[1,2,3]},{"verdict":"replicated"},"A"),
          (e,r,{"verdict":"failed"},"F"),
          (e,{**r,"verification":"No independent verification was performed; only author report."},None,"D"),
          (e,{**r,"uncertainty":"No confidence interval was computed."},None,"B"),
          (e,{**r,"seeds":[42,42,42]},None,"B"),
          ({"status":"development_completed"},{**r,"split":"not heldout; training rows"},None,"C"),
          (e,{**r,"seeds":[1,2,3],"deviations":"threshold changed after seeing test outcomes"},{"verdict":"replicated"},"C"),
          (e,{**r,"seeds":[]},{"verdict":"replicated"},"B"),
          (e,{**r,"seeds":[1,2,3]},{"verdict":"partially"},"B"),
          (e,{**r,"verification_status":"not_verified"},None,"D"),
          (e,{**r,"status":"failed"},{"verdict":"replicated"},"D"),
          (e,{**r,"seeds":[1,2,3]}, {"verdict":"replicated","original_run_id":"other"},"B"),
          (e,{**r,"confidence_interval":{"low":.8,"high":.9,"level":.95,"metric":"accuracy"}},{"verdict":"replicated"},"A"),
        ]
        for e,r,rep,expected in cases:
            with self.subTest(expected=expected,r=r,rep=rep): self.assertEqual(grade_finding(e,r,rep),expected)
    def test_linked_replication_uncertainty(self):
        rep={"verdict":"replicated","experiment_id":"X84","original_run_id":"r"}
        audit={**self.r,"experiment_id":"X84","seeds":[53,54,55]}
        self.assertEqual(grade_finding(self.e,self.r,rep,audit),"A")
        self.assertEqual(grade_finding(self.e,self.r,rep,{**audit,"experiment_id":"wrong"}),"B")

class FrontierGuardTests(unittest.TestCase):
    def test_axes(self):
        a={"id":"a","family":"demo","quality_value":.9,"quality_metric":"accuracy","quality_direction":"higher","cost_value":1.,"cost_kind":"measured","cost_metric":"elapsed","cost_unit":"seconds","boundary":"same workload"}
        b={**a,"id":"b","quality_value":.8,"cost_value":2.}
        self.assertTrue(dominates(a,b))
        for name,value in (("cost_unit","joules"),("quality_metric","coverage"),("family","other"),("cost_metric","setup_plus_elapsed"),("cost_kind","estimated"),("boundary","different cohort"),("quality_direction","lower")):
            with self.subTest(name=name): self.assertFalse(dominates(a,{**b,name:value}))
        self.assertFalse(dominates(a,{**b,"cost_kind":"unknown","cost_value":None}))
        self.assertFalse(mark_frontier([{**a,"cost_kind":"unknown"}])[0]["on_frontier"])
        self.assertFalse(mark_frontier([{**a,"cost_value":float("inf")}])[0]["on_frontier"])
        self.assertTrue(mark_frontier([a,b])[0]["on_frontier"])
