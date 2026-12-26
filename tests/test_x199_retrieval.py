import unittest,copy
from tools.x199_run import paper_index,rank_policy,POLICIES
from tools.x199_audit import candidates,expected,validate,references,outcome
from collections import Counter

class PaperRetrievalTests(unittest.TestCase):
    def test_independent_rank_and_gold(self):
        p={'full_text':[{'section_name':'method','paragraphs':['alpha beta','shared answer']},{'section_name':'results','paragraphs':['shared answer','gamma']},{'section_name':None,'paragraphs':['   ','zeta']}]}
        idx=paper_index(p);u,s,c,m=candidates(p);q='method alpha shared'
        exp=expected(q,u,s,c);actual={'paper':'p','question':'q','policies':{x:rank_policy(idx,q,x) for x in POLICIES}};validate(actual,'p','q',exp)
        census=Counter();r=references({'answers':[{'answer':{'unanswerable':False,'evidence':['shared answer','alpha beta']}},{'answer':{'unanswerable':False,'evidence':['FLOAT SELECTED: table']}},{'answer':{'unanswerable':True,'evidence':[]}}]},m,census)
        self.assertEqual(census['ambiguous_evidence_strings'],1);self.assertEqual(census['unmapped_positive_annotations'],1)
        self.assertEqual(outcome({'shared answer','alpha beta'},r)['complete'],1)
        self.assertEqual(outcome({'shared answer'},r)['complete'],0)
    def test_wrong_receipt_rejected(self):
        p={'full_text':[{'section_name':'method','paragraphs':['alpha beta','gamma']}]};idx=paper_index(p);u,s,c,m=candidates(p);q='alpha gamma'
        a={'paper':'p','question':'q','policies':{x:rank_policy(idx,q,x) for x in POLICIES}}
        a['policies']['flat']['ranks'][0]['bytes']+=1
        with self.assertRaises(AssertionError):validate(a,'p','q',expected(q,u,s,c))
