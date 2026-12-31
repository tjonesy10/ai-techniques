import unittest
from tools.x597_compare import score
from tools.audit_x597 import expected
class Comparison(unittest.TestCase):
    def test_sentinels_and_shapes(self):
        for task,key in [('identification__n_valid_adjustment_sets','n'),('identification__all_minimal_adjustment_sets','adjustment_sets')]:
            r=dict(task_id=task,valid_sets=[],identifiable=False)
            for p,w in [(None,('hold',0)),({},('hold',0)),({key:'non_id'},('correct',1)),({key:'no_backdoor'},('wrong',0)),({key:True},('invalid',0)),({key:'non_id','extra':1},('invalid',0))]:
                self.assertEqual(score(p,r),w);self.assertEqual(expected(task,p,r),w)
    def test_empty_set_is_not_no_set(self):
        t='identification__all_minimal_adjustment_sets';r=dict(task_id=t,valid_sets=[[],['X']],identifiable=True)
        for a,w in [({'adjustment_sets':[[]]},('correct',1)),({'adjustment_sets':[]},('wrong',0))]:
            self.assertEqual(score(a,r),w);self.assertEqual(expected(t,a,r),w)
    def test_graph_order(self):
        t='causal_sketch__skeleton_edges';r=dict(task_id=t,edges=[['A','B'],['B','C']])
        for a,w in [({'skeleton_edges':[{'a':'C','b':'B'},{'a':'B','b':'A'}]},('correct',1)),({'skeleton_edges':[]},('wrong',0))]:
            self.assertEqual(score(a,r),w);self.assertEqual(expected(t,a,r),w)
