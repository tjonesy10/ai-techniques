import unittest
from tools.x687_entailment_gate import candidate,project,prompts,parse
class Tests(unittest.TestCase):
    def setUp(self):
        self.r={"id":"i","leaves":{"sent2":"B","sent1":"A"},"target":"C"}
    def test_projection(self):
        p=project({"id":"i","hypothesis":"C","proof":"SECRET","meta":{"triples":self.r["leaves"],"intermediate_conclusions":{"int1":"SECRET"}}})
        self.assertEqual(set(p),{"id","target","leaves"})
        self.assertNotIn("SECRET"," ".join(prompts(p)))
    def test_baseline(self):
        self.assertEqual(candidate(self.r,"always"),"sent1 & sent2 -> hypothesis;")
        self.assertIsNone(candidate(self.r,"literal"))
    def test_orders(self):
        x,y=prompts(self.r)
        self.assertIn("A) One direct",x);self.assertIn("B) One direct",y)
    def test_consensus(self):
        self.assertIsNone(candidate(self.r,"1",{"i-0":True,"i-1":False}))
        self.assertEqual(candidate(self.r,"2",{"i-0":True,"i-1":True}),candidate(self.r,"always"))
    def test_parse(self):
        raw="LOAD\t1\t1\ni-0\t10\t41\tA\t1\t1\t2\t1\t0\t0\t0\t0\t0\t0\t3\ni-1\t10\t42\tB\t1\t1\t1\t2\t0\t0\t0\t0\t0\t0\t3"
        self.assertEqual(parse(raw,{"i-0":"","i-1":""}),{"i-0":True,"i-1":True})
        with self.assertRaises(ValueError):parse(raw.replace("\tB\t","\tA\t"),{"i-0":"","i-1":""})
        with self.assertRaises(ValueError):parse(raw,{"i-0":""})
