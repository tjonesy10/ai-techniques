import unittest
from tools.text_world_model import observation, parse, learn_effect, effect_logs, candidates, predict, controller


class TextWorldModelTests(unittest.TestCase):
    def test_visible_observation_never_leaks_hidden(self):
        for n in range(16):
            self.assertEqual(observation(n, 1), observation(n+16, 1))
            self.assertEqual(parse(observation(n, 1)), (1,n))

    def test_effect_induction(self):
        self.assertEqual(learn_effect(effect_logs([2,0,3,1])),
                         {"A":4,"B":1,"C":8,"D":2})

    def test_contrast_and_unknown(self):
        masks=candidates([(0,0),(15,1),(1,1)])
        self.assertEqual(masks,[1])
        self.assertEqual(predict("symbolic",{"masks":[1,2]},1),-1)
        self.assertEqual(predict("symbolic",{"masks":[]},31),-1)

    def test_inspect_before_release(self):
        calls=[]
        def engine(a):
            calls.append(a)
            if a=="inspect": return "Clearance denied."
            raise AssertionError(a)
        trace, _=controller("symbolic",{"masks":[17]},observation(1,0),
                              {"A":1,"B":2,"C":4,"D":8},engine)
        self.assertEqual(trace,[["inspect","Clearance denied."]])
        self.assertEqual(calls,["inspect"])
