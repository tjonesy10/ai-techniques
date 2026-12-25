import importlib.util
from pathlib import Path
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]

def load(name, relative):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

worker = load("durable_worker", "src/durable.py")
judge = load("durable_judge", "benchmarks/durable/evaluate.py")

class DurableTests(unittest.TestCase):
    def test_controls(self):
        expected = [(0, "a"), (1, "b")]
        self.assertTrue(judge.accepts(expected, expected, [97, 0], 1))
        self.assertTrue(all(judge.controls(expected).values()))

    def test_ambiguous_commit(self):
        case = {"id": "ambiguous", "faults": [{"step": 0, "phase": "after_effect"}]}
        self.assertFalse(judge.trial("checkpoint", case, ["a", "b"])["accepted"])
        self.assertTrue(judge.trial("keyed_checkpoint", case, ["a", "b"])["accepted"])

    def test_conflicting_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "destination.sqlite"
            worker.perform(path, 0, "a", True)
            with self.assertRaises(ValueError):
                worker.perform(path, 0, "changed", True)
            self.assertEqual(judge.inspect(Path(folder)), ([(0, "a")], 1))

if __name__ == "__main__":
    unittest.main()
