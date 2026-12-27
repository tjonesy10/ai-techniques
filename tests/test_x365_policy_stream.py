import unittest
from tools.x365_policy_stream import Learner, LABELS, ARMS, independent_rank

class PolicyMemoryTests(unittest.TestCase):
    def test_rejected_label_excluded(self):
        x=("test", True, False)
        for arm in ARMS:
            model=Learner(arm)
            self.assertEqual(model.rank(x,set()),LABELS[0])
            self.assertNotEqual(model.rank(x,{LABELS[0]}),LABELS[0])

    def test_exact_latest_does_not_reset_unrelated_scope(self):
        x=("test", True, False); y=("test", False, False)
        model=Learner("exact_latest")
        for _ in range(4):
            model.update(x,"hold",True)
        model.update(y,"hybrid",True)
        model.update(x,"hold",False)
        self.assertEqual(model.get(x,7,"hold"),(0,1))
        self.assertEqual(model.get(y,7,"hybrid"),(1,0))
        self.assertEqual(model.get(x,0,"hold"),(4,1))

    def test_contradiction_reset_retains_source_history_outside_learner(self):
        x=("test", True, False)
        model=Learner("scoped_revision")
        model.update(x,"hold",True)
        model.update(x,"hold",False)
        self.assertEqual(model.get(x,7,"hold"),(0,1))
        self.assertEqual(model.get(x,0,"hold"),(1,1))
        self.assertEqual(model.resets,7)

    def test_independent_rank_for_synthetic_feedback(self):
        x=("a",False,False); y=("b",True,False); z=("a",True,True)
        history=[(x,"hold",True),(x,"hold",True),(y,"hold",False),(y,"hybrid",True),
                 (x,"hold",False),(x,"onsite",True),(z,"hybrid",True),(z,"hybrid",False)]
        for arm in ARMS:
            model=Learner(arm)
            prior=[]
            for feat,label,ok in history:
                for probe in (x,y,z):
                    for blocked in (set(),{"hold"}):
                        self.assertEqual(model.rank(probe,blocked),independent_rank(arm,probe,blocked,prior))
                model.update(feat,label,ok)
                prior.append((feat,label,ok))

if __name__=="__main__":
    unittest.main()
