import unittest
from tools.x447_convfinqa_intent import cases, independent_reference, audit, scores, lexical, agree

class ConvFinQAIntentTests(unittest.TestCase):
    def test_independent_parse_uses_final_operator(self):
        d={'id':'x','filename':'r','annotation':{'dialogue_break':['First?','What percentage does this represent?'],'turn_program':['10','subtract(10, 2), divide(#0, 2)']}}
        rows=list(cases([d]))
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['y'],1)
        refs=independent_reference([d],rows)
        rows[0]['authority']=False
        self.assertTrue(audit(rows,refs))
        rows[0]['y']=0
        self.assertFalse(audit(rows,refs))
    def test_abstention_not_counted_as_correct(self):
        self.assertEqual(scores([{'y':0,'p':-1},{'y':1,'p':0},{'y':1,'p':1}],['p'])['p'],{'correct':1,'wrong':1,'abstain':1})
        self.assertEqual(agree(0,1),-1)
    def test_lexical_precedence(self):
        self.assertEqual(lexical('What is the percentage change?'),1)
        self.assertEqual(lexical('What is the difference?'),0)
        self.assertEqual(lexical('What about this?'),-1)
