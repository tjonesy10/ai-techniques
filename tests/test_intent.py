import unittest
from benchmarks.intent.fixtures import cases
from src.intent_router import direct,resolve

class IntentTest(unittest.TestCase):
    def test_oracles(self):
        for case in cases():
            self.assertEqual(resolve(case["route"],case["events"],case["key"]),case["gold"])
    def test_direct_negation_write_and_date(self):
        for text in ("Not the current status.", "Delete the latest status.", "What was the status on January 5?"):
            self.assertEqual(direct(text),"clarify")
    def test_malformed_route(self):
        with self.assertRaises(ValueError):resolve("delete",[],"key")
