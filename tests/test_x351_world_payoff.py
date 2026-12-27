import unittest,itertools
from tools.x351_world_payoff import REF,compare,mechanical,matrix,signature
class TestPayoff(unittest.TestCase):
    def example(self):
        p=['p','q'];a=['heads','tails'];s=[{'id':'init','terminal':False,'actions':{x:a for x in p}}];tr=[]
        for i,j in itertools.product(range(2),repeat=2):
            k=f't{i}{j}';s.append(dict(id=k,terminal=True,actions={}))
            tr.append(dict(state='init',joint_action=dict(zip(p,(a[i],a[j]))),outcomes=[dict(next_state=k,probability=1.,rewards=dict(zip(p,REF['5'][i][j])))]))
        return dict(players=p,states=s,transitions=tr,initial_distribution=[dict(state='init',probability=1.)],truncated=False,errors=[])
    def test_state_splitting_ordinal(self):
        d=self.example();err,x=mechanical(d);self.assertIsNone(err)
        err,m,labels=matrix(x,'5');self.assertIsNone(err)
        a=compare(m,labels,'5');self.assertTrue(a['free_all']);self.assertTrue(a['exact_ordinal']);self.assertEqual(len(signature(m)[2]),0)
    def test_reward_mutation(self):
        d=self.example();d['transitions'][0]['outcomes'][0]['rewards']={'p':-1,'q':1}
        err,x=mechanical(d);self.assertIsNone(err)
        err,m,labels=matrix(x,'5');self.assertIsNone(err)
        self.assertFalse(compare(m,labels,'5')['free_br'])
    def test_malformed_probability(self):
        d=self.example();d['transitions'][0]['outcomes'][0]['probability']=.5;self.assertEqual(mechanical(d)[0],'malformed')
    def test_relabel_distinguishes_semantics(self):
        m=tuple(tuple(REF['5'][1-i][j] for j in range(2)) for i in range(2))
        a=compare(m,[['heads','tails'],['heads','tails']],'5');self.assertTrue(a['free_all']);self.assertFalse(a['exact_ordinal'])
if __name__=='__main__':unittest.main()
