import unittest
from tools.claim_expression import compile_claim,digest,scope
class ClaimCompilerTests(unittest.TestCase):
    def setUp(self):
        common=dict(family='test',quality_metric='accuracy',quality_direction='higher',cost_metric='fit',cost_unit='seconds',cost_kind='measured',boundary='same cohort')
        self.a=dict(common,id='a',label='A',run_id='run-a',quality_value=.9,cost_value=2)
        self.b=dict(common,id='b',label='B',run_id='run-b',quality_value=.8,cost_value=4)
        self.rows={'a':self.a,'b':self.b}
        self.claim=dict(op='percent_cost_change',axis='cost',a='a',b='b',a_digest=digest(self.a),b_digest=digest(self.b),scope_digest=digest(scope(self.a)),expected=-50,unit='percent')
    def test_valid(self):self.assertEqual(compile_claim(self.claim,self.rows)['status'],'VALID')
    def test_incomparable(self):
        self.b['boundary']='other';self.claim['b_digest']=digest(self.b);self.assertEqual(compile_claim(self.claim,self.rows)['status'],'INCOMPARABLE')
    def test_stale(self):
        self.b['cost_value']=5;self.assertEqual(compile_claim(self.claim,self.rows)['status'],'STALE')
    def test_unit(self):
        self.claim['unit']='seconds';self.assertEqual(compile_claim(self.claim,self.rows)['status'],'UNIT_MISMATCH')
    def test_invalid_number(self):
        self.claim['expected']=-10;self.assertEqual(compile_claim(self.claim,self.rows)['status'],'VALUE_MISMATCH')
    def test_no_arbitrary_prose(self):
        self.claim['rendered']='invented';self.assertEqual(compile_claim(self.claim,self.rows)['status'],'UNSUPPORTED')
    def test_invalid_id_type(self):
        self.claim['a']=[];self.assertEqual(compile_claim(self.claim,self.rows)['status'],'UNSUPPORTED')
    def test_nonpositive_denominator(self):
        self.b['cost_value']=0;self.claim['b_digest']=digest(self.b);self.assertEqual(compile_claim(self.claim,self.rows)['status'],'UNSUPPORTED')
