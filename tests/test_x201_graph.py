import unittest
from tools.x201_run import graph
from tools.x201_audit import graph as audit_graph
class BridgeEvidence(unittest.TestCase):
 def test_graph(self):
    p={'full_text':[{'section_name':'First article','paragraphs':['It describes Second article.']},{'section_name':'Second article','paragraphs':['It was not a duplicate.']},{'section_name':'Third article','paragraphs':['Third article alone.']}]}
    base={(0,0):4.,(1,0):0.,(2,0):1.}
    a=graph(p,base);b=audit_graph(p,base);self.assertEqual(a,b);self.assertEqual(a[0][(1,0)],.25);self.assertEqual(a[2]['edges'],[[[0,0],1]])
 def test_no_duplicate_title(self):
    p={'full_text':[{'section_name':'Alpha','paragraphs':['Beta']},{'section_name':'Beta','paragraphs':['Text']},{'section_name':'BETA','paragraphs':['Text']}]}
    a=graph(p,{(0,0):1.,(1,0):0.,(2,0):0.});self.assertEqual(a[2]['edges'],[])
