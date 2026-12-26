import unittest
from tools.x193_run import candidates,rank,run
from tools.x193_audit import reconstruct

class AirlineTableTest(unittest.TestCase):
    def test_missing_misaligned_and_explicit(self):
        t={'id':'t','row_header':[['Mainline','RPM'],['Regional','RPM']],'column_header':[['2018'],['2019']],'data':[['10','11'],['20','21']]}
        q={'id':'q','table_id':'t','question':'Mainline RPM in 2019?','answers':['11']}
        for table in (t,dict(t,row_header=[]),dict(t,row_header=[['invalid']])):
            rows,_=run([q],{'t':table})
            self.assertEqual(rows[0],reconstruct(q,table))
        self.assertIsNone(candidates(dict(t,row_header=[['invalid']])))
        self.assertEqual(rank(q['question'],candidates(t),'full',False)[0][0],[0,1])
