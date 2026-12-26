import unittest
from tools.x203_run import adapt,expansion
from tools.x201_run import graph
from tools.x203_audit import adapt as audit_adapt
class HybridGraph(unittest.TestCase):
 def test_group(self):
    row={'contexts':[{'wikipedia_title':'Alpha','paragraph_text':'References Beta.'},{'wikipedia_title':'Beta','paragraph_text':'References Gamma.'},{'wikipedia_title':'Alpha','paragraph_text':'Another text.'},{'wikipedia_title':'Gamma','paragraph_text':'End.'}]}
    p,m=adapt(row);self.assertEqual((p,m),audit_adapt(row));self.assertEqual(m[0,1],2)
    base={(0,0):3.,(0,1):0.,(1,0):0.,(2,0):0.};g,div,l=graph(p,base);a,b,e=expansion(p,base,l);self.assertEqual(a,{1:1.});self.assertEqual(b,{1:1.,2:.5});self.assertEqual(e['new_reached'],1)
