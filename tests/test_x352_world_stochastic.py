import unittest
from tools.x352_world_stochastic import REF,audit_reference,compare,dist_matrix
from tools.x351_world_payoff import mechanical
class TestStochastic(unittest.TestCase):
 def test_same_mean_wrong_distribution(self):
  x=compare((((0.,0.,1.,0.),),),[['roll'],['roll']],['a','b'],'2')
  self.assertTrue(x['free_mean']);self.assertFalse(x['free_distribution']);self.assertAlmostEqual(x['exact_max_tv'],5/6)
 def test_reference_and_permutations(self):
  audit_reference()
  x=compare(REF['4'],[['left','center','right'],['left','center','right']],['kicker','goalkeeper'],'4')
  self.assertTrue(x['exact_distribution'])
 def test_forced_stochastic_rewards(self):
  d={'players':['a','b'],'states':[{'id':k,'terminal':k in 'wld','actions':{} if k in 'wld' else {'a':['roll'],'b':['roll']}} for k in ['s','f','w','l','d']],
     'initial_distribution':[{'state':'s','probability':1}],'transitions':[]}
  for state,os in [('s',[('w',15/36,1,-1),('f',21/36,0,0)]),('f',[('l',15/21,-1,1),('d',6/21,0,0)])]:
   d['transitions'].append({'state':state,'joint_action':{'a':'roll','b':'roll'},'outcomes':[{'next_state':k,'probability':p,'rewards':{'a':x,'b':y}} for k,p,x,y in os]})
  err,data=mechanical(d);self.assertIsNone(err)
  err,m,l,z=dist_matrix(data,'2',True);self.assertIsNone(err);self.assertTrue(z);self.assertTrue(compare(m,l,data[0],'2')['exact_distribution'])
if __name__=='__main__':unittest.main()
