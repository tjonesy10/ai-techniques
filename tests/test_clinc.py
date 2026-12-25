import unittest
from tests.optional_deps import require

require("numpy", "scipy", "sklearn", "joblib")
import numpy as np
from benchmarks.clinc.evaluate import metrics,calibrate_gate,gate

class ClincTest(unittest.TestCase):
    def test_reject_all_is_not_accurate_on_known(self):
        pred=np.array(["a","b","a"]);gold=np.array(["a","a","oos"])
        m=metrics(pred,gold,np.zeros(3,dtype=bool))
        self.assertEqual(m["known_correct"],0)
        self.assertIsNone(m["known_selective_accuracy"])
        self.assertEqual(m["oos_recall"],1)
    def test_threshold_rejects_wrong_and_oos(self):
        pred=np.array(["a","b","a"]);gold=np.array(["a","a","oos"])
        maximum=np.array([.9,.1,.2]);gap=np.array([.5,.01,.05])
        t=calibrate_gate(pred,gold,maximum,gap,True)
        actual=gate(maximum,gap,t["threshold"])
        self.assertEqual(actual.tolist(),[True,False,False])
        self.assertEqual(t["validation"]["known_correct"],1)
    def test_unsupported_is_not_correct_known(self):
        p=np.array(["a","b"]);g=np.array(["a","oos"])
        m=metrics(p,g,np.ones(2,dtype=bool))
        self.assertEqual(m["known_correct"],1)
        self.assertEqual(m["oos_accepted"],1)
        self.assertEqual(m["oos_recall"],0)
