import unittest
from tools.x215_run import Case

def event(k,s=None,r=None,e=1):return dict(kind=k,subject=s,revision=r,epoch=e)
class WorldModelTest(unittest.TestCase):
    def test_approval_and_new_evidence(self):
        c=Case('supplier_onboarding',1,1)
        self.assertEqual(c.observe(event('workstream_opened'),1)['operation'],'request_missing')
        c.observe(event('fact_approved','identity_artifact',1),1)
        c.observe(event('fact_approved','bank_artifact',1),1)
        self.assertEqual(c.observe(event('fact_received','identity_artifact',2),2)['operation'],'submit_review')
        self.assertEqual(c.report(2)['outstanding'],[['identity_artifact','pending_review',2]])
    def test_pause_and_followup(self):
        c=Case('risk_audit',1,1)
        c.observe(event('workstream_opened'),1)
        c.observe(event('pause_requested'),2)
        self.assertIsNone(c.follow_up(5))
        c.observe(event('resume_requested'),6)
        self.assertEqual(c.follow_up(9)['epoch'],4)
        self.assertIsNone(c.follow_up(10))
    def test_stale_payment_report(self):
        c=Case('payment_cleanup',1,1)
        c.observe(event('workstream_opened'),1)
        for s in c.evidence:c.observe(event('fact_approved',s,1),1)
        c.observe(event('requirement_revised','legal_entity_profile',2,2),2)
        r=c.report(2)
        self.assertEqual(r['stage'],'pay_waiting_docs')
        self.assertIn(['bank_check','verification_stale',1],r['outstanding'])
        self.assertIn(['tax_check','verification_stale',1],r['outstanding'])
