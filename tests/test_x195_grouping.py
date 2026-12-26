import unittest
from tools.x195_run import groups,calibrate
from tools.x195_audit import components

class Grouping(unittest.TestCase):
    def test_transitive_group_and_empty_paraphrase(self):
        def q(i,t,p,s):return dict(id=i,table_id=t,paraphrase_group=p,question=s)
        qs=[q('a','A','p','One'),q('b','B','p','Two'),q('c','C','','Three'),q('d','D','',' THREE '),q('e','E','','Five'),q('f','F','','Six')]
        t=dict(A=([['x']],[],()),B=([['y']],[],()),C=([['y']],[],()),D=([['z']],[],()),E=([['w']],[],()),F=([['v']],[],()))
        actual=groups(qs,t)
        self.assertEqual(actual,components(qs,t))
        self.assertTrue(all(actual[i]['group']=='a' for i in 'abcd'))
        self.assertNotEqual(actual['e']['group'],actual['f']['group'])
    def test_gate_requires_10(self):
        row={'arm':[[[0,0],.95,3],[[0,1],.1,3]]}
        self.assertIsNone(calibrate([row]*9,[(0,0)]*9,'arm')['gate'])
        self.assertIsNotNone(calibrate([row]*10,[(0,0)]*10,'arm')['gate'])
