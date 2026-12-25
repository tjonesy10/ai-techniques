import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("memory_eval", ROOT / "benchmarks/memory/evaluate.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class MemoryDevelopmentTest(unittest.TestCase):
    def test_judge_accepts_valid_examples(self):
        for _, expected, _ in module.cheat_cases():
            self.assertTrue(module.accepts(expected, expected))

    def test_judge_rejects_all_controls(self):
        for name, expected, fake in module.cheat_cases():
            with self.subTest(name=name):
                self.assertFalse(module.accepts(expected, fake))

    def test_evidence_order_does_not_matter(self):
        gold = {"status": "known", "value": "North", "evidence": ["e1", "e2"]}
        self.assertTrue(module.accepts(gold, dict(gold, evidence=["e2", "e1"])))

    def test_deterministic_candidate_development_cases(self):
        report = module.evaluate(ROOT / "benchmarks/memory/dev-v1.json")
        self.assertEqual(report["split"], "development")
        self.assertEqual(report["results"]["candidate"]["accepted"], report["results"]["candidate"]["total"])
        self.assertEqual(report["results"]["candidate"]["false_disclosures"], 0)


if __name__ == "__main__":
    unittest.main()
