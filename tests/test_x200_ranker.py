import copy, unittest
from tools.x199_run import paper_index
from tools.x200_run import features,selection,golds,pagetext
from tools.x200_audit import raw_features,expected_scores,checked
class LearnedEvidence(unittest.TestCase):
 def setUp(self):
    self.paper={'full_text':[{'section_name':'Results of experiments','paragraphs':['Our score is 13.','Evaluation on benchmark','']},{'section_name':'Training data','paragraphs':['Training used two data sets.']}]}
    self.q='What is the evaluation score?'
 def test_features(self):
    f,r=features(self.paper,self.q,paper_index(self.paper));u,c,m,g,a,b=raw_features(self.paper,self.q)
    self.assertEqual(f.keys(),g.keys())
    for k in f:
        self.assertEqual(f[k].keys(),g[k].keys())
        for i in f[k]:self.assertAlmostEqual(f[k][i],g[k][i],places=12)
    self.assertEqual({k:v[2] for k,v in r.items()},c)
 def test_receipt(self):
    md={'numeric':{'coef':[0.2]*15,'intercept':0.,'iterations':1},'rich':{'coef':[0.1]*2063,'intercept':0.,'iterations':1}}
    u,c,m,e=expected_scores(self.paper,self.q,md);r={'paper':'a','question':'b','policies':{n:{'scores':[[list(k),v] for k,v in sorted(s.items())],'budgets':{str(b):selection(s,c,b,n in ('flat','heading')) for b in (4096,8192)}} for n,s in e.items()}}
    checked(r,'a','b',c,e)
    bad=copy.deepcopy(r);bad['policies']['rich']['scores'][0][1]+=1
    with self.assertRaises(AssertionError):checked(bad,'a','b',c,e)
