import unittest
from tools.x359_code_routing import *
class Routing(unittest.TestCase):
    def test_candidate_choice(self):
        rows=[{"id":"a","code":"def f(x):\n    return x","input":"1","output":"1"},{"id":"b","code":"def f(x):\n    return x","input":"2","output":"2"}]
        r=eligible(rows);self.assertEqual(r[0]["distractor"],"2");self.assertTrue(r[0]["admitted"])
    def test_prompt_literals(self):
        r={"code":"a\nb","input":"1"};p=prompt(r,["1","2"]);self.assertNotIn("\n",p);self.assertIn("A)",p)
    def test_source_route_blind(self):
        h=[dict(case_id="a",reference="1",distractor="2",admitted=True)]
        v=[dict(case_id="a",admitted=True,emitted=True,answer="2")]
        rs=[dict(case_id="a",order=i,q=.9,chosen="1",reference="1",cpu_s=1) for i in (0,1)]
        g,p=calc(rs,h,v);self.assertEqual(g["pooled"]["interpreter_wrong"],1);self.assertEqual(g["pooled"]["hybrid_correct"],0)
