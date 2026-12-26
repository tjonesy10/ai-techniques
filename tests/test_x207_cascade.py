import unittest
from tools.x207_run import risk,make_receipts
from tools.x207_audit import validate

class CascadeTest(unittest.TestCase):
    def test_fixed_policy_selection(self):
        q={str(i):dict(logits=[float(i)/100,0.,-1.],probability=.5,stance='SUPPORT',gate=None,effective_tokens=5+i) for i in range(20)}
        fp={k:r|{'stance':'NEI'} for k,r in q.items()}
        receipts=make_receipts(q,fp)
        self.assertEqual(len(receipts),46)
        for case in receipts:
            chosen=validate(case,case['policy'],case['budget'],q,fp)
            self.assertEqual(sum(x['stance']=='NEI' for x in chosen.values()),case['fp32_count'])
        record=next(x for x in receipts if x['policy']=='combined' and x['budget']==25)
        self.assertEqual({row[0] for row in record['rows'] if row[1]},set(map(str,range(5))))
    def test_neutral_and_gate_boundary(self):
        row=dict(logits=[2.,0.,-2.],probability=.9,stance='SUPPORT')
        self.assertEqual(risk(row,'combined'),0.)
        self.assertEqual(risk(row|{'stance':'NEI'},'combined'),1.)
