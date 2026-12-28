import unittest
from tools.x443_risk_transfer import near,prompt,score,audit

class RiskTransferTest(unittest.TestCase):
    def test_near(self):
        self.assertTrue(near(set('abcde'),set('abcd')))
        self.assertFalse(near(set('abcdef'),set('abc')))
    def test_prompt_data_escape(self):
        s=prompt('quote " and newline\n',0)
        self.assertIn('quote \\" and newline\\n',s)
        self.assertIn('A = ordinary',s)
        self.assertIn('B = ordinary',prompt('test',1))
    def test_abstain_not_correct(self):
        r=[{'label':1,'p':-1},{'label':1,'p':1},{'label':0,'p':1}]
        self.assertEqual(score(r,'p'),dict(correct=1,tp=1,fp=1,wrong=1,abstain=1))
    def test_incomplete_trace(self):
        self.assertFalse(audit([],[]))
