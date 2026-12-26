import unittest
from fractions import Fraction
from tools.x192_run import clarify, make_reviewer

class ClarificationTest(unittest.TestCase):
    def test_explicit_confirmation_and_budget(self):
        a,b,c=(1,1),(1,2),(1,3)
        pairs=[(a,b),(a,c),(c,b)];weights={p:i+1 for i,p in enumerate(pairs)}
        values={a:Fraction(10),b:Fraction(3),c:Fraction(6)}
        for policy in ('ranked','marginal','balanced'):
            out=clarify(pairs,weights,'-',values,True,policy,8,make_reviewer(((a,b),'-'),'-',False))
            self.assertEqual(out['release'],{'op':'-','coords':(a,b),'value':'7'})
            self.assertEqual(sum(1 for role,_,answer in out['events'] if role>=0 and answer),2)
            self.assertEqual(clarify(pairs,weights,'-',values,True,policy,2,make_reviewer(((a,b),'-'),'-',False))['status'],'budget-hold')
            bad=clarify(pairs,weights,'-',values,True,policy,8,make_reviewer(None,'-',False))
            self.assertEqual((bad['status'],bad['units']),('scope-hold',1))
