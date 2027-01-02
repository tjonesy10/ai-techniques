import unittest
from tools.x688_entailment_count import oracle,check_prior,routes,controls
class Tests(unittest.TestCase):
    def test_oracle(self):
        self.assertEqual(oracle({1:{"direct":3,"other":0},2:{"direct":2,"other":4}}),{"max_route_correct":7,"max_exact_zero_unmatched":3})
    def test_route(self):
        ch={"id-0":True,"id-1":False}
        f={"arms":{"1":{"choices":ch},"2":{"choices":ch}}}
        i={"id":"id","leaves":{"sent1":"a","sent2":"b","sent3":"c"},"target":"d"}
        o=routes(i,f)
        self.assertIsNone(o["at_most_two"])
        self.assertIsNotNone(o["always"])
        self.assertIsNone(o["1"])
        i["leaves"].pop("sent3")
        self.assertEqual(routes(i,f)["at_most_two"],"sent1 & sent2 -> hypothesis;")
    def test_prior_mutation(self):
        with self.assertRaises(ValueError):check_prior({"a":1},{"a":2})
    def test_binding(self):
        with self.assertRaises(ValueError):controls({"input_sha256":"x"},[],{},"y","z")
