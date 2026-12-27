import unittest
from tools.x374_trajectory_predict import train,predict,START,END
class Trajectory(unittest.TestCase):
    def test_backoff_and_counts(self):
        a=('call','lookup');b=('result','lookup');c=('call','update')
        model=train([[(0,a),(1,b),(2,END)]]*5+[[(0,c),(1,b),(2,c),(3,END)]]*8)
        self.assertEqual(predict(model,a,b)['variable'],END)
        self.assertEqual(predict(model,c,b)['variable'],c)
        self.assertEqual(predict(model,START,('unknown',''))['fsm'],predict(model,START,('unknown',''))['marginal'])
    def test_tie_is_lexical(self):
        model=train([[(0,('b',''))],[(0,('a',''))]])
        self.assertEqual(predict(model,START,START)['fsm'],('a',''))
