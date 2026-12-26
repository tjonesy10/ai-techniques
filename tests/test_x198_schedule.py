import unittest
try:
    from tools.x198_run import schedule
    from tools.x198_audit import expected_dispatch,validate_dispatch,delta
except ImportError:
    schedule=None

@unittest.skipIf(schedule is None,'optional runtime')
class ScheduleTests(unittest.TestCase):
    def test_schedules_and_padding(self):
        jobs=[dict(id=f'{i:03}',effective_tokens=1+(91-i)%19) for i in range(71)]
        lengths={j['id']:j['effective_tokens'] for j in jobs}
        for policy in ('lexical','global','window64'):
            ordered=schedule(jobs,policy)
            batches=[]
            for i in range(0,len(jobs),8):
                b=ordered[i:i+8];lens=[j['effective_tokens'] for j in b]
                batches.append(dict(ids=[j['id'] for j in b],lengths=lens,pad_to=max(lens)))
            t=dict(batches=len(batches),steps=len(jobs),effective_tokens=sum(lengths.values()),padded_tokens=sum(len(b['ids'])*b['pad_to'] for b in batches))
            validate_dispatch(batches,expected_dispatch(lengths,policy),{j['id']:j for j in jobs},t)
            batches[0]['pad_to']+=1
            with self.assertRaises(AssertionError):validate_dispatch(batches,expected_dispatch(lengths,policy),{j['id']:j for j in jobs},t)
    def test_separate_invariance(self):
        a={'k':dict(logits=[1.,2.,3.],stance='NEI',gate=None)}
        b={'k':dict(logits=[1.,2.1,3.],stance='NEI',gate=None)}
        self.assertEqual(delta(a,b)['changed_logits'],1)
        self.assertEqual(delta(a,b)['decision_flips'],0)
        b['k']['gate']='SUPPORT'
        self.assertEqual(delta(a,b)['decision_flips'],1)
