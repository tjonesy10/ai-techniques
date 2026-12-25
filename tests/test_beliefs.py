import json
import unittest
from src.beliefs import blank,learn,predict,step
class BeliefTests(unittest.TestCase):
    def test_unresolved_relation_becomes_useful(self):
        state=blank("belief",0)
        learn(state,3,1)
        self.assertIsNone(predict(state,2))
        learn(state,1,0)
        self.assertEqual(predict(state,2),1)
        learn(state,2,0)
        self.assertTrue(state["quarantine"])
        self.assertIsNone(predict(state,2))
        answer,cp,read=step("belief",1,2,2,False,json.dumps(state),lambda _:0)
        self.assertEqual(answer,0)
        self.assertTrue(read)
        self.assertFalse(json.loads(cp)["quarantine"])
