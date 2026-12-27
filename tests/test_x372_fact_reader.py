import unittest
from tools.x372_fact_reader import prompt, first
class FactReaderTest(unittest.TestCase):
    def test_json_safe_prompt(self):
        p=prompt("Who?\n","fact\tvalue\nnext",["one","two"])
        self.assertNotIn("\n",p);self.assertNotIn("\t",p)
        self.assertIn('A) "one" B) "two"',p)
    def test_alias_first(self):
        self.assertEqual(first(["", " "*4, "a"*101, "Valid", "Later"]),"Valid")
        self.assertIsNone(first([""," "]))
