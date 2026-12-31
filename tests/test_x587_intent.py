import unittest
from pathlib import Path
from tools import x587_intent as m
class TestIntent(unittest.TestCase):
    def test_development_grammar(self):
        self.assertEqual(m.grammar("What is the overall effect of grit?"),m.canonical(["grit"]))
        self.assertEqual(m.grammar("What is the global interaction of speed and direction?"),m.canonical(["speed","direction"]))
        self.assertIsNone(m.grammar("What is the overall effect of batch low minus high?"))
        self.assertIsNotNone(m.grammar("At rate high, grit high, direction high, batch high, what is the speed effect?"))
    def test_missing_context(self):
        self.assertIsNone(m.grammar("At rate high, what is the grit effect?"))
    def test_mutation(self):
        path=Path("runs/X586-dev-001/ceramic.csv")
        self.assertTrue(all(m.mutations(path).values()))
