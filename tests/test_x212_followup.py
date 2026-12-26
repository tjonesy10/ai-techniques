import unittest
from tools.x212_run import observe,decide

class FollowUpTests(unittest.TestCase):
    def test_receipt_and_pause(self):
        s=dict(paused=False,closed=False,family=None,facts={})
        def evt(kind,day,sub=None,rev=None):
            observe(s,dict(day=day,id=f'{day}/{kind}',event=dict(kind=kind,subject=sub,revision=rev)))
        evt('workstream_opened',1);self.assertTrue(decide('x',4,'c',s)['policy'])
        evt('fact_received',4,'identity_artifact',1);evt('fact_approved',5,'bank_artifact',1)
        self.assertFalse(decide('x',8,'c',s)['policy'])
        evt('requirement_revised',8,'identity_artifact',2);self.assertTrue(decide('x',11,'c',s)['policy'])
        evt('pause_requested',9);self.assertFalse(decide('x',12,'c',s)['policy'])
        evt('resume_requested',12);self.assertTrue(decide('x',15,'c',s)['policy'])
        self.assertFalse(decide('x',16,'c',s)['policy'])
