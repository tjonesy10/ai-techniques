import unittest
from tools.x205_run import schedule
from tools.x205_audit import expected_dispatch,delta,validate_dispatch

class X205ScheduleTest(unittest.TestCase):
    def test_order_padding_and_tie_break_independent(self):
        jobs=[{'id':f'a{i:02d}','effective_tokens':n} for i,n in enumerate([9,7,9,3,1,8,4,10,12,1,2,4])]
        lengths={r['id']:r['effective_tokens'] for r in jobs}
        for policy in ('lexical','global'):
            chosen=schedule(jobs,policy)
            dispatch=[]
            for i in range(0,len(chosen),8):
                ids=[r['id'] for r in chosen[i:i+8]];ls=[lengths[j] for j in ids]
                dispatch.append(dict(ids=ids,lengths=ls,pad_to=max(ls)))
            expected=expected_dispatch(lengths,policy)
            timing=dict(batches=len(dispatch),steps=len(jobs),padded_tokens=sum(len(d['ids'])*d['pad_to'] for d in dispatch),effective_tokens=sum(lengths.values()))
            lookup={r['id']:r for r in jobs}
            validate_dispatch(dispatch,expected,lookup,timing)
            dispatch[0]['pad_to']+=1
            with self.assertRaises(AssertionError):
                validate_dispatch(dispatch,expected,lookup,timing)
    def test_decision_drift_not_just_logit_error(self):
        a={'x':dict(logits=[1.,1.,0.],stance='NEI',gate=None)}
        b={'x':dict(logits=[1.,1.000001,0.],stance='SUPPORT',gate=None)}
        d=delta(a,b)
        self.assertLess(d['max_abs_logit'],1e-4)
        self.assertEqual(d['decision_flips'],1)
