from datetime import datetime, timedelta, timezone
from collections import Counter
from unittest import TestCase
from tools.x629_order_assessment import *

def seq(indices):
    t=datetime(2020,1,1,tzinfo=timezone.utc)
    return [(LABELS[i],t+timedelta(seconds=j)) for j,i in enumerate(indices)]

class Tests(TestCase):
    def test_last_target_mutation(self):
        tab={("global",):Counter({LABELS[1]:8})}
        def run(i):
            return prediction_commitment(predictions("suffix3",tab,[(b"a",N,seq([0,2,i]))]))
        self.assertEqual(run(3),run(4))
    def test_prefix_independence(self):
        a=list(observations(seq([0,1,2,3])))
        b=list(observations(seq([0,1,4,5])))
        self.assertEqual(a[:2],b[:2])
        self.assertNotEqual(a[2],b[2])
    def test_cohort_boundary(self):
        for records in ([(b"a","repair",seq([0,1]))],
                        [(b"a",N,seq([0,1])),(b"a",N,seq([1,2]))]):
            for func in (lambda: list(assessment_inputs(records)),lambda: input_commitment(records)):
                with self.assertRaises(ValueError): func()
    def test_fit_only(self):
        a=[(b"a","fit",seq([0,1])),(b"b","repair",seq([1,2]))]
        b=[a[0],(b"b","repair",seq([3,4])),(b"c",N,seq([5,6]))]
        for arm in FIXED:
            self.assertEqual(fit(arm,a),fit(arm,b))
