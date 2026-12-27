"""Regression controls for frozen transfer and natural-text composition protocols."""
import unittest
import numpy as np
from tools.x335_guarded_transfer import fixture, choose, raw, true_label
from tools.x337_screened_transfer import screened
from tools.x336_boolq_compose import compose, FACTS, DECISIONS

class TransferControls(unittest.TestCase):
    def test_scalar_truth_and_candidate_formula_agree(self):
        X=np.linspace(-2,2,24).reshape(3,8)
        for f in ("linear","square","absolute","sine","exponential","hinge"):
            np.testing.assert_allclose(true_label(f,2,1,2.,.5,X),.5+2*raw(f,X[:,2]))
    def test_reset_and_guarded_ignore_hidden(self):
        t=fixture(100,1)
        altered={**t,"yh":t["yh"]+10000,"ye":t["ye"]-10000}
        for arm in ("reset","blind","fixed","guarded"):
            self.assertEqual(choose(t,100,1,arm,"square"),choose(altered,100,1,arm,"square"))
    def test_screen_ignores_hidden_labels_and_budget(self):
        t=fixture(101,3)
        altered={**t,"yh":t["yh"]+99,"ye":t["ye"]-99}
        for scoped in (False,True):
            a=screened(t,101,3,"linear",scoped)
            self.assertEqual(a,screened(altered,101,3,"linear",scoped))
            self.assertEqual(len(a[1]),8)
            self.assertEqual(len({m[0] for m in a[1]}),8)
    def test_compose_binary_facts_or_abstain(self):
        out={compose(a,b) for a in FACTS for b in FACTS}
        self.assertEqual(out,set(DECISIONS)|{None})
        self.assertIsNone(compose("UNKNOWN","YES"))
        self.assertIsNone(compose("NO","CONTRADICTORY"))
