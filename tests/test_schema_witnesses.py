import unittest
from tools.x525_schema_witnesses import accepts, domain, proposals

class SchemaWitnessTests(unittest.TestCase):
    def test_conditional_scope(self):
        self.assertTrue(accepts({"allOf":[{"if":False},{"then":False}]},3))
        self.assertFalse(accepts({"if":True,"then":False},3))
        self.assertTrue(accepts({"then":False},3))
        self.assertFalse(accepts({"const":1},True))

    def test_dependency_presence(self):
        schema={"dependentRequired":{"a":["b"]}}
        self.assertFalse(accepts(schema,{"a":None}))
        self.assertTrue(accepts(schema,{"a":None,"b":None}))
        self.assertTrue(accepts(schema,["a"]))
        self.assertEqual(len(list(proposals(schema))),4)
        self.assertIn({"a":None},domain(schema,[]))

    def test_unknown_keyword_rejected(self):
        with self.assertRaises(ValueError):
            accepts({"pattern":"a"},"a")

if __name__ == "__main__":
    unittest.main()
